"""Log ke file dan pesan error yang mudah dipahami (tanpa GUI)."""
import logging
import traceback
from logging.handlers import RotatingFileHandler

from .config import data_dir
from .i18n import Translated, join, t
from .services import VSCodeError


def log_file():
    return data_dir() / "logs" / "app.log"


def setup_logging() -> None:
    try:
        log_file().parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(log_file(), maxBytes=500_000, backupCount=2,
                                      encoding="utf-8")
    except OSError:
        handler = logging.NullHandler()  # log gagal tidak boleh menghentikan aplikasi
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True,
                        format="%(asctime)s %(levelname)s %(message)s")


def friendly(error: BaseException) -> str:
    if isinstance(error, OSError) and (error.errno or getattr(error, "winerror", None)):
        if isinstance(error, FileNotFoundError):
            text = t("error.not_found")
        elif isinstance(error, PermissionError):
            text = t("error.permission")
        else:
            text = t("error.file_operation")
        return join("\n\n", [text, error.filename]) if error.filename else text
    if isinstance(error, (OSError, ValueError, VSCodeError)):
        # Pesan buatan aplikasi tetap bisa diterjemahkan ulang; lainnya apa adanya.
        own = error.args[0] if len(error.args) == 1 else None
        return own if isinstance(own, Translated) else str(error)
    return t("error.unexpected")


def details(error: BaseException) -> str:
    text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    return f"{text}\nLog: {log_file()}"
