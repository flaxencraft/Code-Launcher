"""Pencarian, validasi, dan environment Node.js (tanpa GUI)."""
import logging
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .i18n import t

DOWNLOAD_URL = "https://nodejs.org/en/download"
VERSION = re.compile(r"^v\d+\.\d+\.\d+")


@dataclass
class Runtime:
    exe: str = ""
    version: str = ""
    source: str = ""
    warning: str = ""


def _run(args, env=None) -> str:
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=10,
                            stdin=subprocess.DEVNULL, errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise OSError(result.stderr.strip()[:200] or t("node.exit_code", code=result.returncode))
    return result.stdout.strip()


@lru_cache(maxsize=32)
def _version(exe: str, stamp: tuple) -> str:
    # stamp membuat cache kedaluwarsa bila file diganti; kegagalan tidak di-cache.
    return _run([exe, "--version"])


def probe(exe: str) -> tuple[str, str]:
    """(versi, "") bila valid, atau ("", alasan)."""
    path = Path(exe)
    try:
        if not path.is_file():
            return "", t("node.file_missing")
        if path.name.lower() not in ("node.exe", "node"):
            return "", t("node.wrong_name")
        info = path.stat()
        version = _version(str(path), (info.st_mtime_ns, info.st_size))
    except (OSError, subprocess.SubprocessError):
        logging.warning("Node.js gagal dijalankan: %s", exe, exc_info=True)
        return "", t("node.cannot_run")
    if not VERSION.match(version):
        return "", t("node.invalid")
    return version, ""


def clear_cache() -> None:
    _version.cache_clear()


def exe_in_folder(folder: str) -> str:
    base = Path(folder)
    options = (base / "node.exe", base / "node", base / "bin" / "node")
    return str(next((p for p in options if p.is_file()), options[0]))


def chosen(cfg: dict) -> str:
    """Path yang dipilih pengguna; kosong untuk mode otomatis."""
    if cfg["mode"] == "custom":
        return cfg["exe"]
    if cfg["mode"] == "portable" and cfg["portable_dir"]:
        return exe_in_folder(cfg["portable_dir"])
    return ""


def standard_locations() -> list[str]:
    places = (("ProgramW6432", "nodejs"), ("ProgramFiles", "nodejs"),
              ("ProgramFiles(x86)", "nodejs"), ("LOCALAPPDATA", "Programs/nodejs"),
              ("NVM_SYMLINK", ""), ("USERPROFILE", "scoop/apps/nodejs/current"))
    return list(dict.fromkeys(str(Path(os.environ[key], sub, "node.exe"))
                              for key, sub in places if os.environ.get(key)))


def resolve(cfg: dict) -> Runtime:
    """Pilihan pengguna, lalu PATH, lalu lokasi instalasi standar Windows."""
    warning = ""
    if cfg["mode"] != "auto":
        mine = chosen(cfg)
        version, why = probe(mine) if mine else ("", t("node.not_chosen"))
        if version:
            label = t("node.source_custom" if cfg["mode"] == "custom" else "node.source_portable")
            return Runtime(mine, version, label)
        warning = t("node.unusable", why=why)
    candidates = [(t("node.source_path"), shutil.which("node"))]
    candidates += [(t("node.source_windows"), p) for p in standard_locations()]
    for source, exe in candidates:
        if exe and Path(exe).is_file():
            version, _ = probe(exe)
            if version:
                return Runtime(exe, version, source, warning)
    return Runtime(warning=warning)


def environment(cfg: dict) -> dict | None:
    """Environment khusus proses anak. PATH Windows tidak diubah permanen."""
    runtime = resolve(cfg)
    if not runtime.exe:
        return None
    env = os.environ.copy()
    paths = [str(Path(runtime.exe).parent)]
    if cfg["global"]:
        paths.append(cfg["global"])
        env["npm_config_prefix"] = cfg["global"]
    if cfg["cache"]:
        env["npm_config_cache"] = cfg["cache"]
    env["PATH"] = os.pathsep.join([*paths, env.get("PATH", "")])
    return env


def protected_dirs(cfg: dict) -> list[str]:
    """Folder Node.js yang tidak boleh ikut terhapus."""
    exes = (cfg["exe"], resolve(cfg).exe)
    folders = [str(Path(e).parent) for e in exes if e]
    return folders + [cfg[k] for k in ("portable_dir", "cache", "global") if cfg[k]]


def check(cfg: dict) -> list[tuple[str, bool, str]]:
    clear_cache()
    runtime, results = resolve(cfg), []
    if runtime.warning:
        results.append((t("node.your_choice"), False, runtime.warning))
    if not runtime.exe:
        results.append(("Node.js", False, t("node.missing")))
        return results
    results.append(("Node.js", True, f"{runtime.version} ({runtime.source})"))
    results.append((t("node.location"), True, runtime.exe))
    folder = Path(runtime.exe).parent
    cli = next((p for p in (folder / "node_modules/npm/bin/npm-cli.js",
                            folder.parent / "lib/node_modules/npm/bin/npm-cli.js")
                if p.is_file()), None)
    ok, detail = False, t("node.npm_missing")
    if cli:
        try:
            ok, detail = True, _run([runtime.exe, str(cli), "--version"], environment(cfg))
        except (OSError, subprocess.SubprocessError) as exc:
            detail = t("node.npm_failed", error=exc)
    results.append(("npm", ok, detail))
    for label, key in ((t("node.cache_folder"), "cache"), (t("node.global_folder"), "global")):
        if cfg[key]:
            try:
                prepare(cfg[key])
                results.append((label, True, cfg[key]))
            except OSError:
                results.append((label, False, t("node.not_writable", folder=cfg[key])))
    return results


def prepare(folder: str) -> None:
    """Buat folder bila belum ada, lalu pastikan dapat ditulisi."""
    if not Path(folder).is_absolute():
        raise OSError(t("node.need_absolute"))
    Path(folder).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=folder):
        pass
