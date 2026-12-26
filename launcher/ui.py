"""Antarmuka Project Launcher (CustomTkinter)."""
import logging
import threading
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .errors import details, friendly
from .services import ProjectInfo, open_in_vscode, scan_project
from .storage import RecentProjects

BG, SIDEBAR, CARD, HOVER = "#191A1F", "#202127", "#262830", "#353844"
ACCENT, ACCENT_HOVER = "#7C5CFC", "#6847E6"
TEXT, MUTED, SUCCESS, DANGER = "#F3F4F6", "#9EA3B0", "#3DD68C", "#FF7070"
MONTHS = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def font(size: int, bold: bool = False) -> tuple:
    return ("Segoe UI", size, "bold" if bold else "normal")


def format_date(value: datetime | None) -> str:
    if not value:
        return "—"
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}, {value:%H:%M}"


def shorten(text: str, limit: int, keep_end: bool = False) -> str:
    if len(text) <= limit:
        return text
    return "…" + text[1 - limit:] if keep_end else text[: limit - 1] + "…"


class ProjectLauncher(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("Project Launcher")
        self.geometry("960x640")
        self.minsize(840, 600)
        self.recent = RecentProjects()
        self.project: Path | None = None
        self.is_busy = False
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main()
        self._refresh_recent()

    # ---------- Komponen ----------
    def _label(self, master, text, size=13, bold=False, color=TEXT):
        return ctk.CTkLabel(master, text=text, font=font(size, bold),
                            text_color=color, anchor="w", justify="left")

    def _button(self, master, text, command, color=CARD, hover=HOVER):
        return ctk.CTkButton(master, text=text, command=command, height=44,
                             corner_radius=12, font=font(14, True),
                             text_color=TEXT, text_color_disabled="#8C8F9A",
                             fg_color=color, hover_color=hover)

    def _build_sidebar(self):
        side = ctk.CTkFrame(self, width=270, corner_radius=0, fg_color=SIDEBAR)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(2, weight=1)
        self._label(side, "Project Launcher", 20, True).grid(
            row=0, column=0, sticky="w", padx=20, pady=(24, 22))
        self._label(side, "Recent Projects", 13, color=MUTED).grid(
            row=1, column=0, sticky="w", padx=20, pady=(0, 6))
        self.recent_box = ctk.CTkFrame(side, fg_color="transparent")
        self.recent_box.grid(row=2, column=0, sticky="nsew", padx=12)
        self._button(side, "Hapus riwayat", self.clear_recent).grid(
            row=3, column=0, sticky="ew", padx=16, pady=16)

    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=28, pady=22)
        main.grid_columnconfigure((0, 1), weight=1, uniform="half")

        self._label(main, "Buka project Anda", 27, True).grid(
            row=0, column=0, columnspan=2, sticky="w")
        self._label(main, "Pilih folder, lalu buka di Visual Studio Code.",
                    color=MUTED).grid(row=1, column=0, columnspan=2,
                                      sticky="w", pady=(0, 16))

        hero = ctk.CTkFrame(main, corner_radius=18, fg_color=CARD,
                            border_width=1, border_color=HOVER)
        hero.grid(row=2, column=0, columnspan=2, sticky="ew")
        self._label(hero, "Project Name", 12, color=MUTED).pack(
            anchor="w", padx=22, pady=(16, 0))
        self.name_label = self._label(hero, "Belum ada project", 23, True)
        self.name_label.pack(anchor="w", padx=22)
        self._label(hero, "Project Path", 12, color=MUTED).pack(
            anchor="w", padx=22, pady=(8, 0))
        self.path_label = self._label(
            hero, "Klik “Select Project Folder” untuk memulai.")
        self.path_label.pack(anchor="w", padx=22, pady=(0, 16))
        hero.bind("<Configure>", lambda e: self.path_label.configure(
            wraplength=max(200, int(hero._reverse_widget_scaling(e.width)) - 60)))

        self.stats = {}
        titles = (("files", "Jumlah File"), ("folders", "Jumlah Folder"),
                  ("access", "Status Akses"), ("modified", "Terakhir Diubah"))
        for index, (key, title) in enumerate(titles):
            row, column = divmod(index, 2)
            card = ctk.CTkFrame(main, corner_radius=14, fg_color=CARD)
            card.grid(row=3 + row, column=column, sticky="ew", pady=(12, 0),
                      padx=(0, 6) if column == 0 else (6, 0))
            self._label(card, title, 12, color=MUTED).pack(
                anchor="w", padx=18, pady=(10, 0))
            self.stats[key] = self._label(card, "—", 18, True)
            self.stats[key].pack(anchor="w", padx=18, pady=(0, 10))

        self.select_button = self._button(
            main, "Select Project Folder", self.select_folder)
        self.select_button.grid(row=5, column=0, sticky="ew",
                                padx=(0, 6), pady=(18, 0))
        self.open_button = self._button(
            main, "Open in VS Code", self.open_project, ACCENT, ACCENT_HOVER)
        self.open_button.grid(row=5, column=1, sticky="ew",
                              padx=(6, 0), pady=(18, 0))
        self.open_button.configure(state="disabled")

        self.progress = ctk.CTkProgressBar(
            main, height=4, mode="indeterminate",
            progress_color=ACCENT, fg_color=CARD)
        self.progress.grid(row=6, column=0, columnspan=2,
                           sticky="ew", pady=(14, 0))
        self.progress.grid_remove()
        self.status = self._label(main, "Siap.", 12, color=MUTED)
        self.status.grid(row=7, column=0, columnspan=2, sticky="w", pady=(6, 0))

    # ---------- Aksi ----------
    def select_folder(self):
        if self.is_busy:
            return
        chosen = filedialog.askdirectory(
            parent=self, title="Pilih folder project", mustexist=True,
            initialdir=self._initial_dir())
        if chosen:
            self.load_project(Path(chosen))

    def _initial_dir(self) -> str | None:
        return None

    def load_project(self, path: Path):
        self._run_task("Memindai folder…", lambda: scan_project(path),
                       self._show_project,
                       lambda error: self._scan_failed(path, error))

    def open_project(self):
        path = self.project
        if not path:
            return

        def done(_):
            self._set_status(f"{path.name or path} dibuka di VS Code.", SUCCESS)
            self._update_recent(self.recent.add, str(path))

        self._run_task("Membuka Visual Studio Code…",
                       lambda: open_in_vscode(path, self._env()), done, self._fail)

    def _env(self) -> dict | None:
        return None

    def clear_recent(self):
        if self.is_busy:
            return
        if not self.recent.items:
            self._set_status("Riwayat sudah kosong.")
        elif messagebox.askyesno(
                "Hapus riwayat",
                "Hapus semua Recent Projects?\nFolder asli tidak ikut terhapus."):
            self._update_recent(self.recent.clear)
            self._set_status("Riwayat dihapus.", SUCCESS)

    # ---------- Tampilan dan proses latar ----------
    def _show_project(self, info: ProjectInfo):
        ok = info.accessible
        self.project = info.path if ok else None
        self.name_label.configure(text=info.path.name or str(info.path))
        self.path_label.configure(text=str(info.path))
        self.stats["files"].configure(text=str(info.files) if ok else "—")
        self.stats["folders"].configure(text=str(info.folders) if ok else "—")
        self.stats["access"].configure(
            text="Dapat diakses" if ok else "Tidak dapat diakses",
            text_color=SUCCESS if ok else DANGER)
        self.stats["modified"].configure(text=format_date(info.modified))
        self.open_button.configure(state="normal" if ok else "disabled")
        self._refresh_recent()
        if ok:
            self._set_status("Project siap dibuka.", SUCCESS)
        else:
            self._fail(PermissionError(
                f"Folder tidak dapat diakses. Periksa izinnya:\n{info.path}"))

    def _refresh_recent(self):
        for child in self.recent_box.winfo_children():
            child.destroy()
        if not self.recent.items:
            self._label(self.recent_box, "Project yang dibuka muncul di sini.",
                        12, color=MUTED).pack(anchor="w", padx=8)
        for item in self.recent.items:
            path = Path(item)
            text = (f"{shorten(path.name or item, 26)}\n"
                    f"{shorten(str(path.parent), 30, keep_end=True)}")
            button = ctk.CTkButton(
                self.recent_box, text=text, anchor="w", height=54,
                corner_radius=10, font=font(12), text_color=TEXT,
                fg_color=HOVER if path == self.project else "transparent",
                hover_color=HOVER,
                command=lambda p=path: self.load_project(p))
            button.pack(fill="x", pady=2)
            if button._text_label:  # rata kiri untuk teks dua baris
                button._text_label.configure(justify="left")

    def _update_recent(self, action, *args):
        try:
            action(*args)
        except OSError as exc:
            self._fail(exc)
        self._refresh_recent()

    def _scan_failed(self, path: Path, error: Exception):
        if isinstance(error, FileNotFoundError) and str(path) in self.recent.items:
            if messagebox.askyesno("Folder tidak ditemukan",
                                   f"{path}\n\nHapus dari Recent Projects?"):
                self._update_recent(self.recent.remove, str(path))
            self._set_status("Folder tidak ditemukan.", DANGER)
        else:
            self._fail(error)

    def _fail(self, error: BaseException):
        from .dialogs import show_error  # impor di sini agar tidak melingkar
        logging.error("Operasi gagal", exc_info=error)
        message = friendly(error)
        self._set_status(message.splitlines()[0], DANGER)
        try:
            show_error(self, message, details(error))
        except Exception:
            logging.exception("Dialog error gagal dibuka")
            messagebox.showerror("Project Launcher", message)

    def report_callback_exception(self, kind, value, trace):
        """Error dari tombol/event Tk: jangan hilang diam-diam."""
        self._fail(value.with_traceback(trace))

    def _set_status(self, text: str, color: str = MUTED):
        self.status.configure(text=text, text_color=color)

    def _set_busy(self, busy: bool):
        self.is_busy = busy
        if busy:
            self.progress.grid()
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.grid_remove()
        self.select_button.configure(state="disabled" if busy else "normal")
        self.open_button.configure(
            state="normal" if self.project and not busy else "disabled")

    def _run_task(self, message, job, on_success, on_error):
        """Jalankan job() di thread terpisah agar jendela tidak freeze."""
        if self.is_busy:
            return
        self._set_busy(True)
        self._set_status(message)
        outcome = {}

        def work():
            try:
                outcome["value"] = job()
            except Exception as exc:
                outcome["error"] = exc

        thread = threading.Thread(target=work, daemon=True)
        thread.start()

        def poll():  # widget hanya disentuh dari thread utama
            if thread.is_alive():
                self.after(80, poll)
                return
            self._set_busy(False)
            if "error" in outcome:
                on_error(outcome["error"])
            else:
                on_success(outcome["value"])

        self.after(300, poll)
