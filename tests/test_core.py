"""Test logika tanpa GUI: py -m unittest discover -s tests -v"""
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launcher import config, errors, folders, i18n, node, scanner, storage  # noqa: E402

logging.disable(logging.CRITICAL)  # error di test memang disengaja
REAL_NODE = shutil.which("node")


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pl test ")  # path berspasi
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        for patcher in (
                mock.patch.dict(os.environ, {"PROJECT_LAUNCHER_HOME": str(self.tmp / "data")}),
                mock.patch.object(config, "legacy_dir", lambda: self.tmp / "legacy")):
            patcher.start()
            self.addCleanup(patcher.stop)
        node.clear_cache()
        i18n.set_language("en")

    def fake_node(self, text, folder="fake node"):
        """Script yang berpura-pura menjadi node (hanya POSIX)."""
        path = self.tmp / folder / "node"
        path.parent.mkdir(parents=True)
        path.write_text(f"#!/bin/sh\necho {text}\n")
        path.chmod(0o755)
        return path


class ConfigTest(Base):
    def test_first_start_has_neutral_defaults(self):
        cfg = config.ScanConfig()
        self.assertFalse(cfg.setup_done)
        self.assertEqual(cfg.node["mode"], "auto")
        self.assertEqual([cfg.node[k] for k in ("exe", "portable_dir", "cache", "global")],
                         [""] * 4)
        self.assertEqual((cfg.locations, cfg.project_dir, cfg.warning), ([], "", ""))

    def test_persists_and_project_dir_can_change(self):
        cfg = config.ScanConfig()
        cfg.project_dir, cfg.setup_done = str(self.tmp / "my addons"), True
        cfg.add_location(cfg.project_dir)
        cfg.save()
        again = config.ScanConfig()
        self.assertTrue(again.setup_done)
        self.assertEqual(again.roots(), [cfg.project_dir])
        again.project_dir = str(self.tmp / "lain")
        again.save()
        self.assertEqual(config.ScanConfig().project_dir, again.project_dir)

    def test_corrupt_file_is_backed_up(self):
        for bad in (b"{rusak", b"[1, 2]", b"\xff\xfe\x00"):
            file = self.tmp / "data" / "config.json"
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(bad)
            cfg = config.ScanConfig()
            self.assertTrue(cfg.warning)
            self.assertEqual(cfg.node["mode"], "auto")
            self.assertEqual(file.with_suffix(".bak").read_bytes(), bad)

    def test_wrong_types_fall_back(self):
        file = self.tmp / "c.json"
        file.write_text(json.dumps({"version": 3, "depth": "9", "node": {"mode": "x", "exe": 5},
                                    "locations": [1], "scan_on_start": "ya"}))
        cfg = config.ScanConfig(file)
        self.assertEqual((cfg.depth, cfg.node["mode"], cfg.node["exe"], cfg.locations,
                          cfg.scan_on_start), (1, "auto", "", [], False))

    def test_migrates_old_data(self):
        old = self.tmp / "legacy"
        old.mkdir()
        (old / "config.json").write_text(json.dumps({
            "version": 2, "depth": 2, "locations": [{"path": "/x"}],
            "node": {"exe": str(self.tmp / "tidak ada" / "node.exe"), "cache": "Z:\\c"}}))
        (old / "recent.json").write_text(json.dumps(["/x/a"]))
        self.assertFalse(config.ScanConfig().setup_done)  # folder data diganti: diabaikan
        del os.environ["PROJECT_LAUNCHER_HOME"]  # dipulihkan oleh patch.dict
        os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = str(self.tmp / "appdata")
        cfg = config.ScanConfig()
        self.assertTrue(cfg.setup_done)
        self.assertEqual((cfg.depth, cfg.node["mode"], cfg.node["cache"]), (2, "auto", ""))
        self.assertEqual(storage.RecentProjects().items, ["/x/a"])

    def test_reset(self):
        cfg = config.ScanConfig()
        cfg.add_location("/x")
        cfg.depth, cfg.setup_done = 3, True
        cfg.save()
        cfg.reset_settings()
        self.assertEqual((cfg.depth, len(cfg.locations)), (1, 1))
        cfg.reset_all()
        self.assertEqual((cfg.locations, cfg.setup_done), ([], False))
        self.assertTrue(cfg.file.with_suffix(".bak").is_file())

    def test_unavailable_directory(self):
        found, missing = scanner.scan_locations([str(self.tmp / "hilang")], 1,
                                                {"folders": 0, "projects": 0})
        self.assertEqual((found, len(missing)), ([], 1))


class NodeTest(Base):
    def cfg(self, **values):
        return {**config.NODE_DEFAULTS, **values}

    def hide_system_node(self):
        patcher = mock.patch.dict(os.environ, {"PATH": str(self.tmp)})
        patcher.start()
        self.addCleanup(patcher.stop)
        standard = mock.patch.object(node, "standard_locations", lambda: [])
        standard.start()
        self.addCleanup(standard.stop)

    @unittest.skipUnless(REAL_NODE, "Node.js tidak terpasang")
    def test_found_on_path(self):
        runtime = node.resolve(self.cfg())
        self.assertEqual(runtime.source, i18n.t("node.source_path"))
        self.assertRegex(runtime.version, node.VERSION)

    def test_not_found(self):
        self.hide_system_node()
        self.assertEqual(node.resolve(self.cfg()).exe, "")
        self.assertIsNone(node.environment(self.cfg()))
        self.assertFalse(node.check(self.cfg())[0][1])

    @unittest.skipIf(os.name == "nt", "memakai shell script")
    def test_manual_and_portable(self):
        self.hide_system_node()
        fake = self.fake_node("v20.1.0")
        for cfg in (self.cfg(mode="custom", exe=str(fake)),
                    self.cfg(mode="portable", portable_dir=str(fake.parent))):
            self.assertEqual(node.resolve(cfg).version, "v20.1.0")
            self.assertTrue(node.environment(cfg)["PATH"].startswith(str(fake.parent)))

    @unittest.skipIf(os.name == "nt", "memakai shell script")
    def test_invalid_executable_falls_back_with_warning(self):
        self.hide_system_node()
        good = self.fake_node("v22.0.0", "path")
        bad = self.fake_node("halo", "bad")
        os.environ["PATH"] = str(good.parent)
        runtime = node.resolve(self.cfg(mode="custom", exe=str(bad)))
        self.assertEqual(runtime.exe, str(good))
        self.assertIn("can't be used", runtime.warning)

    def test_file_that_cannot_run(self):
        junk = self.tmp / "node.exe"
        junk.write_bytes(b"bukan program")
        version, why = node.probe(str(junk))
        self.assertEqual(version, "")
        self.assertTrue(why)

    def test_empty_settings_protect_nothing_extra(self):
        self.hide_system_node()
        self.assertEqual(node.protected_dirs(self.cfg()), [])
        target = self.tmp / "hapus saya"
        target.mkdir()
        folders.delete_folder(target, node.protected_dirs(self.cfg()))
        self.assertFalse(target.exists())


class ProjectTest(Base):
    def test_friendly_messages(self):
        try:
            open(self.tmp / "tidak ada")
        except OSError as exc:
            self.assertNotIn("Errno", errors.friendly(exc))
            self.assertIn("Traceback", errors.details(exc))
        self.assertNotIn("KeyError", errors.friendly(KeyError("x")))

    def test_no_drive_letter_paths_in_source(self):
        files = [*ROOT.glob("launcher/*.py"), ROOT / "main.pyw", ROOT / "FlaxenLauncher.spec"]
        pattern = re.compile(r"""["'][A-Za-z]:\\""")
        self.assertEqual([f.name for f in files
                          if pattern.search(f.read_text(encoding="utf-8"))], [])


if __name__ == "__main__":
    unittest.main()
