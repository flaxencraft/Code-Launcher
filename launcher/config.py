"""Satu tempat untuk lokasi data, nilai default, dan pengaturan pengguna (tanpa GUI)."""
import copy
import json
import logging
import os
import sys
from pathlib import Path

from .i18n import DEFAULT_LANGUAGE, join, normalize, t
from .scanner import is_inside

APP_NAME = "ProjectLauncher"  # nama folder data; jangan diubah agar data lama tetap terbaca
DISPLAY_NAME = "Flaxen Launcher"  # nama yang dilihat pengguna
ICON = "assets/app.ico"
NODE_MODES = ("auto", "custom", "portable")
# Default sengaja kosong: tidak boleh bergantung pada komputer siapa pun.
NODE_DEFAULTS = {"mode": "auto", "exe": "", "portable_dir": "", "cache": "", "global": ""}


def data_dir() -> Path:
    """Folder data per pengguna. PROJECT_LAUNCHER_HOME dapat menggantinya."""
    override = os.environ.get("PROJECT_LAUNCHER_HOME")
    if override:
        return Path(override)
    if os.name == "nt":
        base = os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming"
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / APP_NAME


def legacy_dir() -> Path:
    """Lokasi data versi lama; hanya dibaca, tidak pernah diubah."""
    return Path.home() / ".project_launcher"


def legacy_file(name: str) -> Path | None:
    """Data versi lama; diabaikan bila lokasi data diganti lewat environment variable."""
    if os.environ.get("PROJECT_LAUNCHER_HOME"):
        return None
    path = legacy_dir() / name
    return path if path.is_file() else None


def resource_dir() -> Path:
    """Folder asset, baik dari source maupun executable PyInstaller."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def saved_language() -> str:
    """Bahasa tersimpan tanpa efek samping; dipakai saat aplikasi gagal dibuka."""
    file = data_dir() / "config.json"
    if not file.exists():
        file = legacy_file("config.json") or file
    try:
        return normalize(json.loads(file.read_text(encoding="utf-8")).get("language"))
    except (OSError, ValueError, AttributeError):
        return DEFAULT_LANGUAGE


def _strings(value) -> list[str]:
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _records(value) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [v for v in value if isinstance(v, dict) and isinstance(v.get("path"), str)]


def _node(saved) -> dict:
    saved = saved if isinstance(saved, dict) else {}
    node = {k: saved[k] if isinstance(saved.get(k), str) else v
            for k, v in NODE_DEFAULTS.items()}
    if saved and "mode" not in saved:  # format lama: pertahankan hanya jika masih ada
        if node["exe"] and Path(node["exe"]).is_file():
            node["mode"] = "custom"
        else:
            node = dict(NODE_DEFAULTS)
    if node["mode"] not in NODE_MODES:
        node["mode"] = "auto"
    alternatives = saved.get("alternatives")
    node["alternatives"] = ({k: _strings(v) for k, v in alternatives.items()}
                            if isinstance(alternatives, dict) else {})
    return node


class ScanConfig:
    def __init__(self, file: Path | None = None):
        self.file = file or data_dir() / "config.json"
        source = self.file
        if file is None and not source.exists():
            source = legacy_file("config.json") or source
        self.warning = ""
        self._load(self._read(source))

    def _read(self, source: Path) -> dict:
        if not source.exists():
            return {}
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("isi bukan objek JSON")
            return data
        except (OSError, ValueError) as exc:
            logging.warning("Konfigurasi tidak terbaca: %s", source, exc_info=exc)
            self.warning = t("config.damaged")
            backup = self.file.with_suffix(".bak")
            try:
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(source.read_bytes())
                self.warning = join("\n\n", [self.warning, t("config.backup", path=backup)])
            except OSError:
                logging.warning("Cadangan gagal dibuat", exc_info=True)
            return {}

    def _load(self, data: dict) -> None:
        self.extra = data  # kunci yang tidak dikenal tetap dipertahankan
        self.locations = [{"path": d["path"], "enabled": bool(d.get("enabled", True))}
                          for d in _records(data.get("locations"))]
        self.projects = [{"path": d["path"], "manual": bool(d.get("manual"))}
                         for d in _records(data.get("projects"))]
        self.favorites = _strings(data.get("favorites"))
        self.hidden = _strings(data.get("hidden"))
        self.node = _node(data.get("node"))
        self.language = normalize(data.get("language"))
        icon, folder = data.get("icon"), data.get("project_dir")
        self.icon = icon if isinstance(icon, str) else ICON
        self.project_dir = folder if isinstance(folder, str) else ""
        self.scan_on_start = data.get("scan_on_start") is True
        depth = data.get("depth")
        # Versi 1 memakai arti kedalaman yang berbeda: direset ke 1.
        valid = data.get("version") in (2, 3) and type(depth) is int
        self.depth = min(max(depth, 1), 8) if valid else 1
        # Pengguna lama yang sudah punya data tidak perlu onboarding lagi.
        upgraded = data.get("version") == 2 and bool(self.locations or self.projects)
        self.setup_done = data.get("setup_done") is True or upgraded

    def save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        keys = ("node", "icon", "locations", "projects", "favorites", "depth", "hidden",
                "project_dir", "scan_on_start", "setup_done", "language")
        data = {**self.extra, **{k: getattr(self, k) for k in keys}, "version": 3}
        temp = self.file.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temp.replace(self.file)

    def reset_settings(self) -> None:
        """Kembalikan pengaturan; daftar project dan favorit tetap."""
        self.node = _node(None)
        self.icon, self.project_dir = ICON, ""
        self.scan_on_start, self.depth = False, 1

    def reset_all(self) -> None:
        """Seperti baru dipasang. File lama disalin ke config.bak."""
        if self.file.is_file():
            self.file.with_suffix(".bak").write_bytes(self.file.read_bytes())
        self._load({})

    def add_location(self, path: str) -> None:
        """Tambahkan lokasi scan, atau aktifkan lagi jika sudah ada."""
        key = os.path.normcase(path)
        for item in self.locations:
            if os.path.normcase(item["path"]) == key:
                item["enabled"] = True
                return
        self.locations.append({"path": path, "enabled": True})

    def roots(self, enabled: bool = True) -> list[str]:
        return [i["path"] for i in self.locations if i["enabled"] == enabled]

    def visible_projects(self) -> list[dict]:
        roots = self.roots()
        # Lokasi scan dan project yang disembunyikan tidak ditampilkan.
        skip = {os.path.normcase(p) for p in
                self.hidden + [i["path"] for i in self.locations]}
        return [p for p in self.projects
                if os.path.normcase(p["path"]) not in skip
                and (p.get("manual") or any(is_inside(p["path"], r) for r in roots))]

    def merge_scan(self, found: list[dict], missing: list[str]) -> None:
        """Pertahankan hasil lama dari drive terlepas atau lokasi nonaktif."""
        keep = missing + self.roots(enabled=False)
        merged = {os.path.normcase(p["path"]): p for p in self.projects
                  if (p.get("manual") and Path(p["path"]).is_dir())
                  or any(is_inside(p["path"], r) for r in keep)}
        for p in found:
            key = os.path.normcase(p["path"])
            merged[key] = {**merged.get(key, {}), **p}
        self.projects = sorted(merged.values(),
                               key=lambda p: Path(p["path"]).name.lower())

    def hide(self, path: str) -> None:
        """Keluarkan dari daftar saja; folder asli tidak disentuh."""
        if path not in self.hidden:
            self.hidden.append(path)
        self.favorites = [p for p in self.favorites if p != path]

    def forget(self, path: str) -> None:
        self.projects = [p for p in self.projects if p["path"] != path]
        self.favorites = [p for p in self.favorites if p != path]
