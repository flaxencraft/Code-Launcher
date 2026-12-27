"""Buat dan hapus folder project dengan validasi (tanpa GUI)."""
import os, re, shutil, stat, sys, uuid
from pathlib import Path
from .i18n import t
from .scanner import LINK_TAGS, is_inside, is_system_path

RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])\s*(\..*)?$", re.I)


def create_folder(parent: str, name: str) -> Path:
    if (not name or len(name) > 255 or name in (".", "..") or name[-1] in " ."
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or RESERVED.match(name)):
        raise ValueError(t("folder.invalid_name", name=repr(name)))
    if not Path(parent).is_dir():
        raise ValueError(t("folder.parent_missing"))
    target = Path(parent, name)
    if os.path.lexists(target):
        raise ValueError(t("folder.name_used", path=target))
    target.mkdir()
    return target


def check_delete(path: Path, protected: list[str]) -> None:
    """Lempar ValueError jika folder tidak boleh dihapus."""
    if not path.is_absolute() or not path.is_dir():
        raise ValueError(t("delete.not_found"))
    if path.is_symlink() or getattr(path.lstat(), "st_reparse_tag", 0) in LINK_TAGS:
        raise ValueError(t("delete.link"))
    real = path.resolve()
    if real.parent == real or is_system_path(str(real)):
        raise ValueError(t("delete.system"))
    app_dir = Path(__file__).resolve().parent.parent
    for item in [*protected, str(Path.home()), str(app_dir),
                 str(Path(sys.executable).parent)]:
        if item and is_inside(str(Path(item).resolve()), str(real)):
            raise ValueError(t("delete.protected", item=item))


def delete_folder(path: Path, protected: list[str]) -> None:
    check_delete(path, protected)
    # Rename dulu: jika folder sedang dipakai, gagal sebelum ada yang terhapus.
    temp = path.with_name(f".deleting-{uuid.uuid4().hex[:8]}")
    path.rename(temp)

    def retry(func, item, _):  # file read-only, mis. isi .git
        os.chmod(item, stat.S_IWRITE | stat.S_IREAD)
        func(item)

    try:
        shutil.rmtree(temp, onerror=retry)
    except OSError as exc:
        if temp.exists() and not path.exists():
            temp.rename(path)
        raise OSError(t("delete.incomplete", error=exc))
