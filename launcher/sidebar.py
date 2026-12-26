"""Sidebar daftar project."""
from pathlib import Path

import customtkinter as ctk

from .ui import (ACCENT, ACCENT_HOVER, CARD, HOVER, MUTED, SIDEBAR, TEXT,
                 font, shorten)

MAX_ROWS = 60  # widget CustomTkinter lambat jika terlalu banyak
COLORS = ("#3670A0", "#43863F", "#A9552F", "#857612", "#0F7F74", "#8A4F9E")
EMPTY = {
    "Discovered": "Tambahkan lokasi, lalu klik Scan Projects.",
    "Recent": "Project yang dibuka muncul di sini.",
    "Favorites": "Tandai project dengan tombol ☆.",
}


class Sidebar(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, width=270, corner_radius=0, fg_color=SIDEBAR)
        self.app = app
        self.buttons, self._key, self._pending = {}, None, None
        self.grid_propagate(False)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(3, weight=1)

        app._label(self, "Flaxen Project Launcher", 18, True).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(22, 14))
        self.search = ctk.CTkEntry(
            self, placeholder_text="Cari project…", height=36, corner_radius=10,
            fg_color=CARD, border_color=HOVER)
        self.search.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12)
        self.search.bind("<KeyRelease>", self._delayed_refresh)
        self.tabs = ctk.CTkSegmentedButton(
            self, values=list(EMPTY), font=font(12), selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            command=lambda _: app._refresh_recent())
        self.tabs.set("Discovered")
        self.tabs.grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=8)
        self.rows = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.rows.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=4)

        app._button(self, "Add Scan Location", app.add_location).grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 0))
        self.scan_button = app._button(self, "Scan Projects", app.scan_projects)
        self.scan_button.grid(row=5, column=0, columnspan=2, sticky="ew",
                              padx=12, pady=6)
        for column, (text, command) in enumerate((
                ("Pengaturan", app.open_settings),
                ("Hapus riwayat", app.clear_recent))):
            button = app._button(self, text, command)
            button.configure(width=100, height=34, font=font(12))
            button.grid(row=6, column=column, sticky="ew", pady=(0, 12),
                        padx=(12, 3) if column == 0 else (3, 12))

    def _delayed_refresh(self, _event):
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = self.after(200, self.app._refresh_recent)

    def render(self, tab, paths, selected):
        # Bangun ulang hanya jika daftar berubah, agar double-click tetap bekerja.
        if (tab, paths) != self._key:
            self._key = (tab, list(paths))
            for child in self.rows.winfo_children():
                child.destroy()
            self.buttons = {}
            for path in paths[:MAX_ROWS]:
                self._add_row(path)
            hint = ""
            if not paths:
                hint = ("Tidak ada yang cocok." if self.search.get()
                        else EMPTY[tab])
            elif len(paths) > MAX_ROWS:
                hint = f"+{len(paths) - MAX_ROWS} lainnya, gunakan pencarian."
            if hint:
                label = self.app._label(self.rows, hint, 12, color=MUTED)
                label.configure(wraplength=220)
                label.pack(anchor="w", padx=8, pady=6)
        for path, button in self.buttons.items():
            button.configure(fg_color=HOVER if path == selected else "transparent")

    def _add_row(self, path):
        app, project = self.app, Path(path)
        icon = (project.name[:1] or "•").upper()  # inisial, tanpa membaca isi
        color = COLORS[sum(map(ord, project.name)) % len(COLORS)]
        row = ctk.CTkFrame(self.rows, fg_color="transparent")
        row.pack(fill="x", pady=2)
        mark = ctk.CTkLabel(row, text=icon, width=30, height=30, corner_radius=8,
                            fg_color=color, text_color="white", font=font(11, True))
        mark.pack(side="left", padx=(4, 6))
        button = ctk.CTkButton(
            row, anchor="w", height=50, width=180, corner_radius=10,
            font=font(12), text_color=TEXT, fg_color="transparent",
            hover_color=HOVER,
            text=(f"{shorten(project.name or path, 22)}\n"
                  f"{shorten(str(project.parent), 25, keep_end=True)}"),
            command=lambda: app.load_project(project))
        button.pack(side="left", fill="x", expand=True)
        if button._text_label:
            button._text_label.configure(justify="left")
        mark.bind("<Button-1>", lambda _: app.load_project(project))
        for widget in (mark, button):
            widget.bind("<Double-Button-1>", lambda _: app.open_path(project))
        self.buttons[path] = button
