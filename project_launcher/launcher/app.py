"""Flaxen Project Launcher: menambahkan scanner di atas tampilan dasar (ui.py)."""
import logging
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import node
from .config import ScanConfig, data_dir, resource_dir
from .errors import friendly
from .folders import check_delete, create_folder, delete_folder
from .scanner import is_inside, is_system_path, scan_locations
from .services import scan_project
from .onboarding import SetupWizard
from .settings import SettingsDialog
from .sidebar import Sidebar
from .terminal_view import TerminalPanel
from .ui import (ACCENT_HOVER, DANGER, HOVER, MUTED, SUCCESS, TEXT,
                 ProjectLauncher)


class FlaxenLauncher(ProjectLauncher):
    def __init__(self):
        self.store = ScanConfig()
        self.shown: Path | None = None
        self.rescan_pending = False
        self.scanning = False
        self.quiet_scan = False
        self.selection = 0
        self.terminal = None
        super().__init__()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.title("Flaxen Project Launcher")
        self._apply_icon()
        self.after(300, self._startup)

    # ---------- Startup dan pengaturan ----------
    def _startup(self):
        if self.store.warning:
            messagebox.showwarning("Project Launcher", self.store.warning)
        if not self.store.setup_done:
            self.open_wizard()
        elif self.store.scan_on_start and self.store.roots():
            self.quiet_scan = True
            self.scan_projects()
        else:
            self.check_environment()

    def check_environment(self):
        """Beri tahu lewat status jika folder default atau Node.js bermasalah."""
        cfg, folder = self.store.node, self.store.project_dir

        def done(runtime):
            problems = []
            if folder and not Path(folder).is_dir():
                problems.append(f"Folder project default tidak tersedia: {folder}")
            if not runtime.exe:
                problems.append("Node.js tidak ditemukan. Buka Pengaturan > Node.js.")
            elif runtime.warning:
                problems.append(f"{runtime.warning} Sementara memakai {runtime.source}.")
            if problems:
                self._set_status("\n".join(problems), DANGER)

        self._background(lambda: node.resolve(cfg), done, self._fail)

    def open_wizard(self):
        SetupWizard(self)

    def reset_settings(self):
        self.store.reset_settings()
        self._save_config()
        self._set_status("Pengaturan dikembalikan ke awal.", SUCCESS)

    def reset_all(self):
        try:
            self.store.reset_all()
        except OSError as exc:
            self._fail(exc)
            return
        self._update_recent(self.recent.clear)
        self._clear_selection()
        self._save_config()
        self.open_wizard()

    def _apply_icon(self):
        base = resource_dir()
        try:
            if sys.platform == "win32":  # agar taskbar memakai ikon aplikasi
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Flaxen.ProjectLauncher")
            if (base / self.store.icon).is_file():
                self.iconbitmap(str(base / self.store.icon))
        except Exception:  # ikon bersifat opsional
            logging.info("Ikon tidak dapat dipasang", exc_info=True)

    def _env(self):
        return node.environment(self.store.node)

    # ---------- Terminal ----------
    def open_terminal(self):
        if not self.terminal:
            self.terminal = TerminalPanel(self)
        self.main_frame.grid_remove()
        self.terminal.grid(row=0, column=1, sticky="nsew", padx=28, pady=22)
        if not self.terminal.session:
            self.terminal.start()
        self.terminal.entry.focus_set()

    def _on_close(self):
        if self.terminal:
            if not self.terminal.confirm("Menutup aplikasi"):
                return
            self.terminal.stop_session()
        self.destroy()

    # ---------- Folder project ----------
    def create_project_folder(self):
        if self.is_busy:
            return
        parent = filedialog.askdirectory(parent=self, title="Pilih folder induk", mustexist=True,
                                         initialdir=self._initial_dir())
        if not parent:
            return
        name = ctk.CTkInputDialog(title="Create Project Folder", text="Nama folder baru:").get_input()
        if name is None:
            return
        try:
            path = create_folder(parent, name)
        except (OSError, ValueError) as exc:
            self._fail(exc)
            return
        self.store.projects = [p for p in self.store.projects if p["path"] != str(path)]
        self.store.projects.append({"path": str(path), "manual": True})
        self.store.hidden = [p for p in self.store.hidden if p != str(path)]
        self.sidebar.search.delete(0, "end")
        self.sidebar.tabs.set("Discovered")
        self._save_config()
        self.load_project(path)
        messagebox.showinfo("Create Project Folder", f"Folder dibuat:\n{path}")

    def delete_project_folder(self):
        path = self.shown
        if not path or self.is_busy:
            return
        session = self.terminal and self.terminal.session
        if session and session.alive() and is_inside(session.cwd, str(path)):
            messagebox.showwarning("Delete Project Folder", "Tutup dulu sesi terminal di folder ini.")
            return
        protected = [i["path"] for i in self.store.locations] + [
            self.store.project_dir, str(data_dir()), *node.protected_dirs(self.store.node)]
        try:
            check_delete(path, protected)
        except (OSError, ValueError) as exc:
            self._fail(exc)
            return
        if not messagebox.askyesno(
                "Hapus folder PERMANEN",
                f"Nama: {path.name}\nLokasi: {path}\n\nFolder dan SELURUH isinya akan dihapus "
                "permanen (tidak masuk Recycle Bin). Lanjutkan?", icon="warning", default="no"):
            return

        def done(_):
            gone = lambda p: is_inside(p, str(path))
            self.store.projects = [p for p in self.store.projects if not gone(p["path"])]
            self.store.favorites = [p for p in self.store.favorites if not gone(p)]
            self.store.hidden = [p for p in self.store.hidden if not gone(p)]
            for item in [p for p in self.recent.items if gone(p)]:
                self._update_recent(self.recent.remove, item)
            self._clear_selection()
            self._save_config()
            self._set_status("Folder dihapus.", SUCCESS)
            messagebox.showinfo("Delete Project Folder", f"Folder dihapus:\n{path}")

        self._run_task("Menghapus folder…", lambda: delete_folder(path, protected), done, self._fail)

    def _clear_selection(self):
        self.selection += 1
        self.shown = self.project = None
        self.name_label.configure(text="Belum ada project")
        self.path_label.configure(text="—")
        self.type_label.configure(text="Project Type: —")
        for label in self.stats.values():
            label.configure(text="—", text_color=TEXT)
        self.open_button.configure(state="disabled")

    def _update_folder_buttons(self):
        self.create_button.configure(state="disabled" if self.is_busy else "normal")
        ready = self.shown and not self.is_busy and self.shown.is_dir()
        self.delete_button.configure(state="normal" if ready else "disabled")

    def _build_sidebar(self):
        self.sidebar = Sidebar(self)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

    def _build_main(self):
        super()._build_main()
        main = self.main_frame = self.status.master
        ctk.CTkButton(main, text="Terminal", width=100, height=30, corner_radius=9, fg_color=HOVER,
                      hover_color=ACCENT_HOVER, command=self.open_terminal
                      ).grid(row=0, column=1, sticky="e")
        self.progress.grid_configure(row=7)
        self.progress.grid_remove()
        self.status.grid_configure(row=8)
        self.create_button = self._button(main, "Create Project Folder", self.create_project_folder)
        self.delete_button = self._button(main, "Delete Project Folder", self.delete_project_folder,
                                          hover="#A63D47")
        for column, button in enumerate((self.create_button, self.delete_button)):
            button.configure(height=34, font=("Segoe UI", 12, "bold"))
            button.grid(row=6, column=column, sticky="ew", pady=(10, 0),
                        padx=(0, 6) if column == 0 else (6, 0))
        self.delete_button.configure(state="disabled")
        self.status.configure(wraplength=600)
        hero = self.name_label.master
        self.type_label = self._label(hero, "Project Type: —", color=MUTED)
        self.type_label.pack(anchor="w", padx=22, after=self.name_label)
        self.favorite_button = ctk.CTkButton(
            hero, text="☆ Favorit", width=96, height=30, corner_radius=9,
            fg_color=HOVER, hover_color=ACCENT_HOVER, command=self.toggle_favorite)
        self.favorite_button.configure(height=26)
        self.favorite_button.place(relx=1, x=-14, y=10, anchor="ne")
        ctk.CTkButton(
            hero, text="Hapus dari daftar", width=130, height=26, corner_radius=9,
            fg_color=HOVER, hover_color="#A63D47", command=self.remove_project,
        ).place(relx=1, x=-118, y=10, anchor="ne")

    # ---------- Daftar dan pilihan ----------
    def _refresh_recent(self):
        """Dipakai juga oleh kelas dasar: menyegarkan daftar di sidebar."""
        tab = self.sidebar.tabs.get()
        if tab == "Recent":
            paths = self.recent.items
        elif tab == "Favorites":
            paths = self.store.favorites
        else:
            paths = [p["path"] for p in self.store.visible_projects()]
        query = self.sidebar.search.get().strip().lower()
        paths = [p for p in paths if query in Path(p).name.lower()]
        self.sidebar.render(tab, paths, str(self.shown))
        self._update_folder_buttons()
        favorite = str(self.shown) in self.store.favorites
        self.favorite_button.configure(text="★ Favorit" if favorite else "☆ Favorit")

    def load_project(self, path: Path):
        self.selection += 1
        ticket = self.selection
        self.shown, self.project = path, None
        self.open_button.configure(state="disabled")
        self.name_label.configure(text=path.name or str(path))
        self.path_label.configure(text=str(path))
        self.type_label.configure(text="Project Type: Folder")
        for label in self.stats.values():
            label.configure(text="…", text_color=TEXT)
        self._refresh_recent()

        def done(info):
            if ticket == self.selection:  # abaikan pilihan yang sudah usang
                self._show_project(info)

        def failed(error):
            if ticket == self.selection:
                self._scan_failed(path, error)

        self._background(lambda: scan_project(path), done, failed)

    def open_path(self, path: Path):
        self.project = path
        self.open_project()

    def toggle_favorite(self):
        if not self.shown:
            self._set_status("Pilih project terlebih dahulu.")
            return
        key, favorites = str(self.shown), self.store.favorites
        favorites.remove(key) if key in favorites else favorites.append(key)
        self._save_config()

    def remove_project(self):
        path = self.shown
        if not path:
            self._set_status("Pilih project terlebih dahulu.")
        elif messagebox.askyesno(
                "Hapus dari daftar",
                f"{path}\n\nHapus dari daftar? Folder asli tidak akan dihapus."):
            self.store.hide(str(path))
            self._save_config()
            self._update_recent(self.recent.remove, str(path))
            self._set_status("Dihapus dari daftar. Folder asli tetap ada.", SUCCESS)

    def _scan_failed(self, path: Path, error: Exception):
        if not isinstance(error, FileNotFoundError):
            self._fail(error)
            return
        self.stats["access"].configure(text="Tidak tersedia", text_color=DANGER)
        self._set_status("Folder tidak ditemukan.", DANGER)
        if messagebox.askyesno(
                "Folder tidak ditemukan",
                f"{path}\n\nHapus dari daftar project?\n"
                "Pilih No jika drive sedang tidak terpasang."):
            self.store.forget(str(path))
            self._save_config()
            self._update_recent(self.recent.remove, str(path))

    # ---------- Scanner ----------
    def _initial_dir(self) -> str | None:
        folder = self.store.project_dir
        return folder if folder and Path(folder).is_dir() else None

    def pick_location(self, parent, title) -> str | None:
        """Dialog pilih folder dengan penolakan folder sistem."""
        chosen = filedialog.askdirectory(parent=parent, title=title, mustexist=True,
                                         initialdir=self._initial_dir())
        if not chosen:
            return None
        path = Path(chosen)
        if is_system_path(str(path)):
            messagebox.showwarning(
                "Lokasi ditolak", "Folder sistem tidak dipindai.", parent=parent)
            return None
        if path.parent == path and not messagebox.askyesno(
                "Pindai seluruh drive?",
                f"{path} adalah seluruh drive dan bisa lama. Tambahkan?", parent=parent):
            return None
        return str(path)

    def add_location(self, parent=None):
        path = self.pick_location(parent or self, "Pilih lokasi scan")
        if path:
            self.store.add_location(path)
            self._save_config()
            self.scan_projects()  # langsung pindai

    def set_project_dir(self, path: str):
        self.store.add_location(path)
        self.store.project_dir = path
        self._save_config()

    def open_settings(self, tab="Umum"):
        SettingsDialog(self, tab)

    def scan_projects(self):
        if self.scanning:
            self.rescan_pending = True  # ulangi setelah scan ini selesai
            return
        roots, depth = self.store.roots(), self.store.depth
        if not roots:
            messagebox.showinfo(
                "Scan Projects",
                "Tambahkan atau aktifkan lokasi lewat Add Scan Location.")
            return
        self.scanning = True
        progress = {"folders": 0, "projects": 0}
        self.sidebar.scan_button.configure(state="disabled", text="Memindai…")
        self._update_progress()
        self._background(lambda: scan_locations(roots, depth, progress),
                         self._scan_done, self._scan_error)
        self._tick(progress)

    def _tick(self, progress):
        if self.scanning:
            self._set_status(f"Memindai… {progress['folders']} folder diperiksa, "
                             f"{progress['projects']} project ditemukan")
            self.after(200, self._tick, progress)

    def _scan_ended(self):
        self.scanning = False
        self.sidebar.scan_button.configure(state="normal", text="Scan Projects")
        self._update_progress()

    def _scan_error(self, error):
        self._scan_ended()
        self.rescan_pending = self.quiet_scan = False
        self._fail(error)

    def _scan_done(self, result):
        found, missing = result
        self._scan_ended()
        self.store.merge_scan(found, missing)
        self.sidebar.search.delete(0, "end")
        self.sidebar.tabs.set("Discovered")
        self._save_config()
        if self.rescan_pending:
            self.rescan_pending = False
            self.scan_projects()
            return
        message = f"Scan selesai: {len(found)} project ditemukan."
        self._set_status(message, SUCCESS)
        if missing:
            message += "\n\nLokasi tidak tersedia:\n" + "\n".join(missing)
        if self.quiet_scan:  # scan saat startup tidak memunculkan dialog
            self.quiet_scan = False
            if missing:
                self._set_status(message.replace("\n\n", " "), DANGER)
            self.check_environment()
            return
        messagebox.showinfo("Scan Projects", message)

    # ---------- Bantuan ----------
    def _save_config(self):
        try:
            self.store.save()
        except OSError as exc:
            logging.error("Pengaturan gagal disimpan", exc_info=exc)
            messagebox.showwarning(
                "Project Launcher", f"Pengaturan tidak dapat disimpan.\n\n{friendly(exc)}")
        self._refresh_recent()

    def _set_busy(self, busy: bool):
        super()._set_busy(busy)
        self._update_folder_buttons()
        self._update_progress()

    def _update_progress(self):
        if self.scanning or self.is_busy:
            self.progress.grid()
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.grid_remove()

    def _background(self, job, done, failed):
        outcome = {}

        def work():
            try:
                outcome["value"] = job()
            except Exception as exc:
                outcome["error"] = exc

        thread = threading.Thread(target=work, daemon=True)
        thread.start()

        def poll():
            if thread.is_alive():
                self.after(60, poll)
            elif "error" in outcome:
                failed(outcome["error"])
            else:
                done(outcome["value"])

        self.after(60, poll)
