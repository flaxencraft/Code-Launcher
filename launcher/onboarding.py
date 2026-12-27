"""Panduan awal empat langkah untuk pengguna baru."""
from pathlib import Path

import customtkinter as ctk

from . import node
from .dialogs import NodePanel
from .i18n import t
from .services import find_vscode
from .ui import ACCENT, ACCENT_HOVER, BG, CARD, HOVER, font

STEPS = ("welcome", "node", "folder", "done")


class SetupWizard(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app, fg_color=BG)
        self.app, self.step, self.panel = app, 0, None
        self.folder = app.store.project_dir
        self.title(t("wizard.title"))
        self.geometry("640x560")
        self.transient(app)
        self.after(200, self.grab_set)
        self.heading = ctk.CTkLabel(self, text="", font=font(18, True), anchor="w")
        self.heading.pack(fill="x", padx=24, pady=(20, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=24, pady=16)
        self.next = app._button(bar, t("wizard.next"), self._next, ACCENT, ACCENT_HOVER)
        self.next.pack(side="right")
        self.prev = app._button(bar, t("wizard.back"), self._back)
        self.prev.pack(side="right", padx=8)
        app._button(bar, t("wizard.skip"), self._skip).pack(side="left")
        self.body = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=14)
        self.body.pack(fill="both", expand=True, padx=24)
        self._render()

    def _text(self, text):
        ctk.CTkLabel(self.body, text=text, wraplength=530, justify="left",
                     anchor="w").pack(fill="x", padx=8, pady=8)

    def _render(self):
        for child in self.body.winfo_children():
            child.destroy()
        self.heading.configure(text=t("wizard.step", number=self.step + 1, total=len(STEPS),
                                      name=t(f"wizard.step_{STEPS[self.step]}")))
        self.prev.configure(state="normal" if self.step else "disabled")
        self.next.configure(text=t("wizard.finish" if self.step == 3 else "wizard.next"))
        (self._welcome, self._node, self._folder, self._summary)[self.step]()

    def _welcome(self):
        self._text(t("wizard.intro"))
        self._text(t("wizard.vscode_found" if find_vscode() else "wizard.vscode_missing"))
        self._text(t("wizard.later"))

    def _node(self):
        self._text(t("wizard.node_help"))
        self.panel = NodePanel(self.body, self.app, advanced=False)
        self.panel.pack(fill="x", padx=8)

    def _folder(self):
        self._text(t("wizard.folder_help"))
        self._text(t("wizard.folder_selected", folder=self.folder or t("wizard.none")))
        ctk.CTkButton(self.body, text=t("wizard.choose_folder"), fg_color=HOVER,
                      hover_color=ACCENT_HOVER, command=self._choose).pack(anchor="w", padx=8)

    def _summary(self):
        runtime = node.resolve(self.app.store.node)
        self._text(t("wizard.node_found", version=runtime.version, source=runtime.source,
                     exe=runtime.exe) if runtime.exe else t("wizard.node_missing"))
        self._text(t("wizard.folder", folder=self.folder or t("settings.not_chosen")))

    def _choose(self):
        path = self.app.pick_location(self, t("main.pick_project"))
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
