"""Jendela Pengaturan: Umum, Node.js, dan Project."""
import os
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from .config import data_dir
from .dialogs import NodePanel
from .i18n import LANGUAGES, get_language, t
from .ui import ACCENT, ACCENT_HOVER, BG, CARD, HOVER, MUTED, shorten

DANGER_HOVER = "#A63D47"


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, app, tab="general"):
        super().__init__(app, fg_color=BG)
        self.app = app
        self.geometry("680x580")
        self.transient(app)
        self.after(200, self.grab_set)
        self.footer = self.tabs = None
        self._build(tab)

    def _build(self, tab, node_draft=None):
        """Susun isi jendela dalam bahasa aktif. Dipanggil ulang saat bahasa diganti."""
        app = self.app
        if self.tabs:
            self.footer.destroy()
            self.tabs.destroy()
        self.title(t("settings.title"))
        self.footer = ctk.CTkFrame(self, fg_color="transparent")
        self.footer.pack(side="bottom", fill="x", padx=16, pady=(0, 16))
        app._button(self.footer, t("settings.save_close"), self.save_close,
                    ACCENT, ACCENT_HOVER).pack(side="right")
        self.tabs = ctk.CTkTabview(self, fg_color=CARD, segmented_button_selected_color=ACCENT,
                                   segmented_button_selected_hover_color=ACCENT_HOVER)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(8, 12))
        self.names = {key: str(t(f"settings.tab_{key}")) for key in ("general", "node", "project")}
        for name in self.names.values():
            self.tabs.add(name)
        general = ctk.CTkScrollableFrame(self.tabs.tab(self.names["general"]),
                                         fg_color="transparent")
        general.pack(fill="both", expand=True)
        self._general(general)
        scroll = ctk.CTkScrollableFrame(self.tabs.tab(self.names["node"]), fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        self.node_panel = NodePanel(scroll, app, cfg=node_draft)
        self.node_panel.pack(fill="x")
        self._project(self.tabs.tab(self.names["project"]))
        self.tabs.set(self.names[tab])

    def _change_language(self, name):
        code = next(code for code, label in LANGUAGES.items() if label == name)
        if code == get_language():
            return
        draft = self.node_panel.collect()  # isian Node.js yang belum disimpan tetap ada
        self.app.change_language(code)
        self.after(10, self._build, "general", draft)  # setelah callback menu selesai

    def _note(self, master, text):
        label = self.app._label(master, text, 12, color=MUTED)
        label.configure(wraplength=580)
        label.pack(anchor="w", padx=8, pady=(2, 12))
        return label

    def _action(self, master, text, command, hover=ACCENT_HOVER):
        button = ctk.CTkButton(master, text=text, command=command, width=220,
                               fg_color=HOVER, hover_color=hover)
        button.pack(anchor="w", padx=8)
        return button

    # ---------- Umum ----------
    def _general(self, tab):
        store = self.app.store
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(anchor="w", padx=8, pady=(4, 12))
        ctk.CTkLabel(row, text=t("settings.language")).pack(side="left", padx=(0, 12))
        self.language = ctk.CTkOptionMenu(row, width=180, values=list(LANGUAGES.values()),
                                          command=self._change_language)
        self.language.set(LANGUAGES[get_language()])
        self.language.pack(side="left")
        value = ctk.BooleanVar(value=store.scan_on_start)

        def toggle():
            store.scan_on_start = bool(value.get())
            self.app._save_config()

        ctk.CTkSwitch(tab, text=t("settings.scan_on_start"), variable=value,
                      progress_color=ACCENT, command=toggle).pack(anchor="w", padx=8, pady=8)
        self._note(tab, t("settings.scan_on_start_note"))
        self._action(tab, t("settings.open_data"), self._open_data)
        self._note(tab, t("settings.data_note", path=data_dir()))
        self._action(tab, t("settings.wizard"), self._wizard)
        self._note(tab, t("settings.wizard_note"))
        self._action(tab, t("settings.reset"), self._reset, DANGER_HOVER)
        self._note(tab, t("settings.reset_note"))
        self._action(tab, t("settings.restore"), self._restore_all, DANGER_HOVER)
        self._note(tab, t("settings.restore_note"))

    def _open_data(self):
        folder = data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(folder)
        else:
            webbrowser.open(folder.as_uri())

    def _wizard(self):
        self.destroy()
        self.app.open_wizard()

    def _reset(self):
        if messagebox.askyesno(t("settings.reset"), t("settings.reset_confirm"),
                               parent=self):
            self.destroy()
            self.app.reset_settings()

    def _restore_all(self):
        if messagebox.askyesno(
                t("settings.restore"), t("settings.restore_confirm"), parent=self, icon="warning", default="no"):
            self.destroy()
            self.app.reset_all()

    # ---------- Project ----------
    def _project(self, tab):
        app = self.app
        self.default_label = self._note(tab, "")
        self._action(tab, t("settings.choose_default"), self._choose_default)
        self._note(tab, t("settings.default_note"))
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(side="bottom", fill="x", pady=(8, 0))
        ctk.CTkButton(bar, text=t("scan.add_location"), fg_color=HOVER,
                      command=self._add).pack(side="left", padx=4)
        ctk.CTkButton(bar, text=t("settings.rescan"), width=80, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=self._rescan).pack(side="right", padx=4)
        depth = ctk.CTkOptionMenu(bar, width=70, values=[str(n) for n in range(1, 9)],
                                  command=self._set_depth)
        depth.set(str(app.store.depth))
        depth.pack(side="right", padx=8)
        ctk.CTkLabel(bar, text=t("settings.depth")).pack(side="right")
        if app.store.hidden:
            restore = ctk.CTkButton(
                tab, fg_color=HOVER,
                text=t("settings.restore_hidden", count=len(app.store.hidden)))
            restore.configure(command=lambda: self._restore(restore))
            restore.pack(side="bottom", anchor="w", padx=4, pady=(6, 0))
        self.rows = ctk.CTkScrollableFrame(tab, fg_color=BG, corner_radius=12, height=120)
        self.rows.pack(fill="both", expand=True)
        self._render()

    def _render(self):
        folder = self.app.store.project_dir
        self.default_label.configure(
            text=t("settings.default_folder", folder=folder or t("settings.not_chosen")))
        for child in self.rows.winfo_children():
            child.destroy()
        if not self.app.store.locations:
            self.app._label(self.rows, t("settings.no_location"), color=MUTED).pack(pady=20)
        for location in self.app.store.locations:
            row = ctk.CTkFrame(self.rows, fg_color="transparent")
            row.pack(fill="x", pady=4)
            enabled = ctk.BooleanVar(value=location["enabled"])
            ctk.CTkSwitch(
                row, text=shorten(location["path"], 55, keep_end=True),
                variable=enabled, progress_color=ACCENT,
                command=lambda i=location, v=enabled: self._toggle(i, v.get()),
            ).pack(side="left", padx=4)
            ctk.CTkButton(row, text=t("settings.remove"), width=70, fg_color=HOVER, hover_color=DANGER_HOVER,
                          command=lambda i=location: self._remove(i)).pack(side="right")

    def _choose_default(self):
        path = self.app.pick_location(self, t("settings.pick_default"))
        if path:
            self.app.set_project_dir(path)
            self._render()
            self.app.scan_projects()

    def _restore(self, button):
        self.app.store.hidden.clear()
        self.app._save_config()
        button.destroy()

    def _add(self):
        self.app.add_location(parent=self)
        self._render()

    def _toggle(self, location, value):
        location["enabled"] = bool(value)
        self.app._save_config()

    def _remove(self, location):
        if messagebox.askyesno(
                t("settings.remove_title"),
                t("settings.remove_confirm", path=location["path"]), parent=self):
            self.app.store.locations.remove(location)
            if location["path"] == self.app.store.project_dir:
                self.app.store.project_dir = ""
            self.app._save_config()
            self._render()

    def _set_depth(self, value):
        self.app.store.depth = int(value)
        self.app._set_status(t("settings.depth_hint"))
        self.app._save_config()

    def _rescan(self):
        if self._apply_node():
            self.destroy()
            self.app.scan_projects()

    def _apply_node(self) -> bool:
        if self.node_panel.changed() and not self.node_panel.save():
            self.tabs.set(self.names["node"])
            return False
        return True

    def save_close(self):
        if self._apply_node():
            self.app._save_config()
            self.destroy()
            self.app._set_status(t("settings.saved"))
            self.app.check_environment()
