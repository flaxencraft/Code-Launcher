"""Panduan awal empat langkah untuk pengguna baru."""
from pathlib import Path

import customtkinter as ctk

from . import node
from .dialogs import NodePanel
from .services import find_vscode
from .ui import ACCENT, ACCENT_HOVER, BG, CARD, HOVER, font

STEPS = ("Selamat datang", "Node.js", "Folder project", "Selesai")


class SetupWizard(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app, fg_color=BG)
        self.app, self.step, self.panel = app, 0, None
        self.folder = app.store.project_dir
        self.title("Panduan Awal")
        self.geometry("640x560")
        self.transient(app)
        self.after(200, self.grab_set)
        self.heading = ctk.CTkLabel(self, text="", font=font(18, True), anchor="w")
        self.heading.pack(fill="x", padx=24, pady=(20, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=24, pady=16)
        self.next = app._button(bar, "Lanjut", self._next, ACCENT, ACCENT_HOVER)
        self.next.pack(side="right")
        self.prev = app._button(bar, "Kembali", self._back)
        self.prev.pack(side="right", padx=8)
        app._button(bar, "Lewati panduan", self._skip).pack(side="left")
        self.body = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=14)
        self.body.pack(fill="both", expand=True, padx=24)
        self._render()

    def _text(self, text):
        ctk.CTkLabel(self.body, text=text, wraplength=530, justify="left",
                     anchor="w").pack(fill="x", padx=8, pady=8)

    def _render(self):
        for child in self.body.winfo_children():
            child.destroy()
        self.heading.configure(text=f"Langkah {self.step + 1} dari 4: {STEPS[self.step]}")
        self.prev.configure(state="normal" if self.step else "disabled")
        self.next.configure(text="Selesai" if self.step == 3 else "Lanjut")
        (self._welcome, self._node, self._folder, self._summary)[self.step]()

    def _welcome(self):
        self._text("Project Launcher membantu Anda menemukan folder project (misalnya addon "
                   "Minecraft Bedrock), membukanya di Visual Studio Code, dan menjalankan "
                   "perintah lewat terminal bawaan.")
        self._text("Visual Studio Code: " + (
            "sudah terpasang." if find_vscode() else
            "belum ditemukan. Pasang dengan opsi 'Add to PATH' agar tombol Open in VS Code bekerja."))
        self._text("Semua pilihan di panduan ini bisa diubah nanti lewat Pengaturan.")

    def _node(self):
        self._text("Node.js dibutuhkan untuk menjalankan perintah project (npm). Jika belum "
                   "terpasang, klik Unduh Node.js, pasang, lalu klik Periksa. Anda juga boleh "
                   "melanjutkan dan mengaturnya nanti.")
        self.panel = NodePanel(self.body, self.app, advanced=False)
        self.panel.pack(fill="x", padx=8)

    def _folder(self):
        self._text("Pilih folder induk tempat project Anda berada. Setiap subfolder di dalamnya "
                   "akan muncul sebagai project. Boleh dilewati.")
        self._text(f"Folder dipilih: {self.folder or 'belum ada'}")
        ctk.CTkButton(self.body, text="Pilih folder…", fg_color=HOVER, hover_color=ACCENT_HOVER,
                      command=self._choose).pack(anchor="w", padx=8)

    def _summary(self):
        runtime = node.resolve(self.app.store.node)
        self._text(f"Node.js: {runtime.version} ({runtime.source})\n{runtime.exe}"
                   if runtime.exe else "Node.js: belum ditemukan (atur nanti di Pengaturan).")
        self._text(f"Folder project: {self.folder or 'belum dipilih'}")

    def _choose(self):
        path = self.app.pick_location(self, "Pilih folder project")
        if path:
            self.folder = path
            self._render()

    def _back(self):
        self.step = max(self.step - 1, 0)
        self._render()

    def _next(self):
        if self.step == 1 and not self.panel.save():
            return
        if self.step == 3:
            self._finish()
            return
        self.step += 1
        self._render()

    def _finish(self):
        store = self.app.store
        store.setup_done = True
        if self.folder and Path(self.folder).is_dir():
            self.app.set_project_dir(self.folder)
        else:
            self.app._save_config()
        self.destroy()
        if store.roots():
            self.app.scan_projects()
        else:
            self.app.check_environment()

    def _skip(self):
        self.app.store.setup_done = True
        self.app._save_config()
        self.destroy()
