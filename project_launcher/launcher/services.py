"""Logika tanpa GUI: membaca informasi folder dan menjalankan VS Code."""
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class ProjectInfo:
    path: Path
    files: int = 0
    folders: int = 0
    modified: datetime | None = None
    accessible: bool = True


class VSCodeError(Exception):
    """Kesalahan saat mencari atau menjalankan VS Code."""


def scan_project(path: Path) -> ProjectInfo:
    """Hitung isi direktori utama (tidak rekursif)."""
    if not path.is_dir():
        raise FileNotFoundError(f"Folder tidak ditemukan:\n{path}")
    files = folders = 0
    try:
        newest = path.stat().st_mtime
        with os.scandir(path) as entries:
            for entry in entries:
                try:
                    if entry.is_dir():
                        folders += 1
                    else:
                        files += 1
                    newest = max(newest, entry.stat().st_mtime)
                except OSError:
                    continue  # item terkunci atau symlink rusak
    except OSError:
        return ProjectInfo(path, accessible=False)
    return ProjectInfo(path, files, folders, datetime.fromtimestamp(newest))


def find_vscode() -> str | None:
    """Cari command `code` di PATH, lalu di lokasi instalasi umum Windows."""
    found = shutil.which("code")
    if found:
        return found
    for variable, sub in (("LOCALAPPDATA", "Programs"), ("PROGRAMFILES", ""),
                          ("PROGRAMFILES(X86)", "")):
        base = os.environ.get(variable)
        if base:
            candidate = Path(base, sub, "Microsoft VS Code", "bin", "code.cmd")
            if candidate.is_file():
                return str(candidate)
    return None


def open_in_vscode(folder: Path, env: dict | None = None) -> None:
    code = find_vscode()
    if not code:
        raise VSCodeError(
            "Command 'code' tidak ditemukan.\n\n"
            "Pasang Visual Studio Code dan aktifkan opsi 'Add to PATH', "
            "lalu buka ulang Project Launcher."
        )
    if not folder.is_dir():
        raise VSCodeError(f"Folder project sudah tidak ada:\n{folder}")

    target = str(folder)
    if os.name == "nt":
        if target.endswith("\\"):  # root drive, mis. D:\
            target += "\\"
        # Kutip eksplisit agar nama folder berisi spasi, & atau () tetap aman.
        command = f'cmd.exe /d /s /c ""{code}" "{target}""'
    else:
        command = [code, target]

    # Output ke file sementara (bukan pipe) agar tidak menunggu VS Code ditutup.
    with tempfile.TemporaryFile() as log:
        try:
            result = subprocess.run(
                command,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=log,
                timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise VSCodeError(
                "Gagal menjalankan VS Code. Coba buka VS Code secara manual, "
                "lalu ulangi dari Project Launcher.") from exc
        if result.returncode != 0:
            log.seek(0)
            detail = log.read().decode(errors="replace").strip()[:500]
            raise VSCodeError(
                f"VS Code gagal dibuka (kode {result.returncode}).\n{detail}"
            )
