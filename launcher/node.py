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
        raise OSError(result.stderr.strip()[:200] or f"kode {result.returncode}")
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
            return "", "File tidak ditemukan."
        if path.name.lower() not in ("node.exe", "node"):
            return "", "Pilih file bernama node.exe."
        info = path.stat()
        version = _version(str(path), (info.st_mtime_ns, info.st_size))
    except (OSError, subprocess.SubprocessError):
        logging.warning("Node.js gagal dijalankan: %s", exe, exc_info=True)
        return "", "File tidak bisa dijalankan (rusak atau tidak cocok dengan komputer ini)."
    if not VERSION.match(version):
        return "", "File ini bukan Node.js yang valid."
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
        version, why = probe(mine) if mine else ("", "Lokasi belum dipilih.")
        if version:
            label = "File pilihan Anda" if cfg["mode"] == "custom" else "Node.js portable"
            return Runtime(mine, version, label)
        warning = f"Node.js pilihan Anda tidak bisa dipakai. {why}"
    candidates = [("PATH sistem", shutil.which("node"))]
    candidates += [("Instalasi Windows", p) for p in standard_locations()]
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
        results.append(("Pilihan Anda", False, runtime.warning))
    if not runtime.exe:
        results.append(("Node.js", False, "Belum ditemukan. Pasang Node.js atau pilih lokasinya."))
        return results
    results.append(("Node.js", True, f"{runtime.version} ({runtime.source})"))
    results.append(("Lokasi", True, runtime.exe))
    folder = Path(runtime.exe).parent
    cli = next((p for p in (folder / "node_modules/npm/bin/npm-cli.js",
                            folder.parent / "lib/node_modules/npm/bin/npm-cli.js")
                if p.is_file()), None)
    ok, detail = False, "Tidak ditemukan di samping Node.js ini."
    if cli:
        try:
            ok, detail = True, _run([runtime.exe, str(cli), "--version"], environment(cfg))
        except (OSError, subprocess.SubprocessError) as exc:
            detail = f"Gagal dijalankan: {exc}"
    results.append(("npm", ok, detail))
    for label, key in (("Folder cache", "cache"), ("Folder paket global", "global")):
        if cfg[key]:
            try:
                prepare(cfg[key])
                results.append((label, True, cfg[key]))
            except OSError:
                results.append((label, False, f"Tidak bisa ditulisi: {cfg[key]}"))
    return results


def prepare(folder: str) -> None:
    """Buat folder bila belum ada, lalu pastikan dapat ditulisi."""
    if not Path(folder).is_absolute():
        raise OSError("Lokasi folder harus lengkap, mis. diawali huruf drive.")
    Path(folder).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=folder):
        pass
