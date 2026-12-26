"""Log ke file dan pesan error yang mudah dipahami (tanpa GUI)."""
import logging
import traceback
from logging.handlers import RotatingFileHandler

from .config import data_dir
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
            text = ("File atau folder tidak ditemukan. Pastikan drive masih terpasang "
                    "dan lokasinya belum dipindah.")
        elif isinstance(error, PermissionError):
            text = ("Akses ditolak. Tutup program yang sedang memakai file tersebut, "
                    "atau pilih lokasi lain.")
        else:
            text = ("Operasi file gagal. Periksa ruang penyimpanan dan drive, "
                    "lalu coba lagi.")
        return f"{text}\n\n{error.filename}" if error.filename else text
    if isinstance(error, (OSError, ValueError, VSCodeError)):
        return str(error)  # pesan buatan aplikasi, sudah dalam bahasa pengguna
    return "Terjadi kesalahan tak terduga. Coba ulangi, atau lihat Detail teknis."


def details(error: BaseException) -> str:
    text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    return f"{text}\nLog: {log_file()}"
