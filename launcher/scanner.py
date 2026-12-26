"""Pemindaian berbasis folder: setiap subfolder adalah project (tanpa GUI)."""
import os

IGNORED = {
    "node_modules", "venv", "__pycache__", "appdata", "windows",
    "system volume information", "program files", "program files (x86)",
    "programdata", "recovery",
}
LINK_TAGS = {0xA0000003, 0xA000000C}  # junction dan symlink Windows


def is_inside(child: str, root: str) -> bool:
    child = os.path.normcase(os.path.abspath(child))
    root = os.path.normcase(os.path.abspath(root))
    return child == root or child.startswith(os.path.join(root, ""))


def is_system_path(path: str) -> bool:
    keys = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData")
    return any(os.environ.get(k) and is_inside(path, os.environ[k]) for k in keys)


def _is_candidate(entry) -> bool:
    """Folder asli yang bukan folder tersembunyi/sistem. Isinya tidak diperiksa."""
    if entry.name.startswith((".", "$")) or entry.name.lower() in IGNORED:
        return False
    try:
        if not entry.is_dir(follow_symlinks=False):
            return False
        info = entry.stat(follow_symlinks=False)
    except OSError:
        return False
    return getattr(info, "st_reparse_tag", 0) not in LINK_TAGS


def scan_locations(roots: list[str], max_depth: int, progress: dict):
    """Kembalikan (daftar project, lokasi yang tidak tersedia)."""
    found, missing, visited = {}, [], set()
    locations = {os.path.normcase(os.path.abspath(r)) for r in roots}
    for root in sorted(roots, key=len, reverse=True):
        if not os.path.isdir(root):
            missing.append(root)
            continue
        stack = [(os.path.abspath(root), 0)]
        while stack:
            path, depth = stack.pop()
            key = os.path.normcase(path)
            if key in visited:
                continue
            visited.add(key)
            if depth and key not in locations:  # folder induk bukan project
                found[key] = {"path": path}
                progress["projects"] = len(found)
            if depth >= max_depth:
                continue
            try:
                with os.scandir(path) as entries:
                    stack += [(e.path, depth + 1) for e in entries if _is_candidate(e)]
            except OSError:
                continue
            progress["folders"] += 1
    return list(found.values()), missing
