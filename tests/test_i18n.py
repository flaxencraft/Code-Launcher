"""Test lokalisasi (tanpa GUI)."""
import ast
import json
import os
import re
import string
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launcher import config, errors, i18n  # noqa: E402
from launcher.i18n import STRINGS, t  # noqa: E402

SOURCES = [*ROOT.glob("launcher/*.py"), ROOT / "main.pyw"]
BRAND = {"Flaxen Launcher", "Node.js"}  # nama, tidak diterjemahkan
LOG_ONLY = {"isi bukan objek JSON"}  # hanya masuk log, tidak pernah ditampilkan


class I18nTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        patcher = mock.patch.dict(os.environ, {"PROJECT_LAUNCHER_HOME": str(self.data)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(i18n.set_language, "en")
        i18n.set_language("en")

    def test_english_is_default(self):
        self.assertEqual(config.ScanConfig().language, "en")
        self.assertEqual(config.saved_language(), "en")

    def test_invalid_or_missing_stored_language(self):
        for value in ("fr", "", None, 5, ["id"]):
            (self.data / "config.json").write_text(json.dumps({"version": 3, "language": value}))
            self.assertEqual(config.ScanConfig().language, "en", value)
            self.assertEqual(config.saved_language(), "en", value)

    def test_language_persists(self):
        cfg = config.ScanConfig()
        cfg.language = "id"
        cfg.save()
        self.assertEqual(config.ScanConfig().language, "id")
        self.assertEqual(config.saved_language(), "id")
        cfg.reset_settings()
        self.assertEqual(cfg.language, "id")
        cfg.reset_all()
        self.assertEqual(cfg.language, "en")

    def test_every_entry_is_complete(self):
        fields = lambda s: {f for _, f, _, _ in string.Formatter().parse(s) if f}
        for key, entry in STRINGS.items():
            self.assertEqual(len(entry), len(i18n.LANGUAGES), key)
            self.assertTrue(all(entry), key)
            self.assertEqual(fields(entry[0]), fields(entry[1]), key)

    def test_keys_used_in_code_exist(self):
        for file in SOURCES:
            if file.name == "i18n.py":  # berisi contoh di docstring
                continue
            for key in re.findall(r'\bt\("([\w.]+)"', file.read_text(encoding="utf-8")):
                self.assertIn(key, STRINGS, file.name)
        families = {"month": range(1, 13), "stat": ("files", "folders", "access", "modified"),
                    "tab": ("discovered", "recent", "favorites"),
                    "empty": ("discovered", "recent", "favorites"),
                    "settings.tab_": ("general", "node", "project"),
                    "node.mode_": ("auto", "custom", "portable"),
                    "node.hint_": ("auto", "custom", "portable"),
                    "node.field_": ("exe", "portable_dir", "cache", "global"),
                    "wizard.step_": ("welcome", "node", "folder", "done"),
                    "terminal": ("clear", "restart", "stop", "copy", "paste", "bottom", "end",
                                 "confirm_quit", "confirm_new", "confirm_end")}
        for prefix, names in families.items():
            for name in names:
                separator = "" if prefix.endswith("_") else "."
                self.assertIn(f"{prefix}{separator}{name}", STRINGS)

    def test_no_hardcoded_interface_text(self):
        found = []
        for file in SOURCES:
            for call in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                if not isinstance(call, ast.Call):
                    continue
                name = getattr(call.func, "attr", getattr(call.func, "id", ""))
                values = [k.value for k in call.keywords
                          if k.arg in ("text", "title", "placeholder_text")]
                if name in ("_label", "_button", "_note", "_action", "_small", "_text",
                            "_set_status", "askyesno", "showinfo", "showwarning",
                            "showerror", "ValueError", "OSError", "VSCodeError",
                            "FileNotFoundError", "PermissionError", "title"):
                    values += call.args
                for value in values:
                    # f-string hanya berisi teks tetapnya; isi {...} adalah data.
                    parts = value.values if isinstance(value, ast.JoinedStr) else [value]
                    words = [p.value for p in parts
                             if isinstance(p, ast.Constant) and isinstance(p.value, str)]
                    if any(c.isalpha() for w in words if w not in BRAND | LOG_ONLY
                           for c in w.replace("\n", " ")):
                        found.append(f"{file.name}:{value.lineno}")
        self.assertEqual(found, [])

    def test_missing_key_and_bad_values_do_not_crash(self):
        with mock.patch.object(i18n.logging, "warning") as warning:
            self.assertEqual(t("tidak.ada"), "tidak.ada")
            self.assertIn("{name}", t("status.opened", salah=1))
        self.assertTrue(warning.called)

    def test_text_can_be_translated_again(self):
        date = t("date.format", day=1, month=t("month.5"), year=2026, time="10:00")
        status = i18n.join(" ", [t("status.ready"), date])
        self.assertEqual(status, "Ready. 1 May 2026, 10:00")
        i18n.set_language("id")
        self.assertEqual(status.current(), "Siap. 1 Mei 2026, 10:00")
        self.assertEqual(str(status), "Ready. 1 May 2026, 10:00")  # teks lama tidak berubah

    def test_error_messages_follow_language(self):
        message = errors.friendly(ValueError(t("delete.system")))
        i18n.set_language("id")
        self.assertEqual(message.current(), STRINGS["delete.system"][1])
        self.assertEqual(errors.friendly(KeyError("x")), STRINGS["error.unexpected"][1])


if __name__ == "__main__":
    unittest.main()
