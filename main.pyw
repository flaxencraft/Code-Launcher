"""Flaxen Launcher. Double-click file ini, atau jalankan: py main.pyw"""
import logging
import sys


def _fatal(message: str) -> None:
    """Tampilkan dialog agar jendela tidak hilang tanpa penjelasan."""
    from tkinter import Tk, messagebox

    from launcher.config import DISPLAY_NAME

    Tk().withdraw()
    messagebox.showerror(DISPLAY_NAME, message)
    sys.exit(1)


def main() -> None:
    from launcher.config import saved_language
    from launcher.errors import log_file, setup_logging
    from launcher.i18n import set_language, t

    setup_logging()
    set_language(saved_language())
    try:
        from launcher.app import FlaxenLauncher

        FlaxenLauncher().mainloop()
    except ImportError as exc:
        logging.exception("Komponen tidak lengkap")
        _fatal(t("fatal.missing", detail=exc))
    except Exception as exc:
        logging.exception("Aplikasi gagal dijalankan")
        _fatal(t("fatal.start", detail=f"{type(exc).__name__}: {exc}", log=log_file()))


if __name__ == "__main__":
    main()
