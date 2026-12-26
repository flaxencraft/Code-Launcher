"""Project Launcher. Double-click file ini, atau jalankan: py main.pyw"""
import logging
import sys


def _fatal(message: str) -> None:
    """Tampilkan dialog agar jendela tidak hilang tanpa penjelasan."""
    from tkinter import Tk, messagebox

    Tk().withdraw()
    messagebox.showerror("Project Launcher", message)
    sys.exit(1)


def main() -> None:
    from launcher.errors import log_file, setup_logging

    setup_logging()
    try:
        from launcher.app import FlaxenLauncher

        FlaxenLauncher().mainloop()
    except ImportError as exc:
        logging.exception("Komponen tidak lengkap")
        _fatal("Komponen aplikasi belum terpasang.\n\nJalankan di folder project:\n"
               f"py -m pip install -r requirements.txt\n\nDetail: {exc}")
    except Exception as exc:
        logging.exception("Aplikasi gagal dijalankan")
        _fatal(f"Aplikasi gagal dijalankan.\n\nDetail: {type(exc).__name__}: {exc}\n"
               f"Log: {log_file()}")


if __name__ == "__main__":
    main()
