"""Dialog error dan panel pengaturan Node.js."""
import webbrowser
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from . import node
from .errors import friendly
from .ui import ACCENT, ACCENT_HOVER, BG, CARD, DANGER, HOVER, MUTED, SUCCESS


def show_error(parent, message: str, detail: str = "") -> None:
    ErrorDialog(parent, message, detail)


class ErrorDialog(ctk.CTkToplevel):
    def __init__(self, parent, message, detail):
        super().__init__(parent, fg_color=BG)
        self.title("Project Launcher")
        self.geometry("540x240")
        self.transient(parent)
        self.after(200, self.grab_set)
        ctk.CTkLabel(self, text=message, wraplength=500, justify="left",
                     anchor="w").pack(fill="x", padx=20, pady=(20, 12))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=20, pady=16)
        ctk.CTkButton(bar, text="Tutup", width=100, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, command=self.destroy).pack(side="right")
        self.box = ctk.CTkTextbox(self, fg_color=CARD, wrap="word")
        self.box.insert("1.0", detail)
        self.box.configure(state="disabled")
        self.shown = False
        if detail:
            ctk.CTkButton(bar, text="Detail teknis", width=120, fg_color=HOVER,
                          command=self.toggle).pack(side="left")
            ctk.CTkButton(bar, text="Salin detail", width=110, fg_color=HOVER,
                          command=lambda: self._copy(detail)).pack(side="left", padx=8)

    def toggle(self):
        self.shown = not self.shown
        if self.shown:
            self.geometry("640x500")
            self.box.pack(fill="both", expand=True, padx=20)
        else:
            self.box.pack_forget()
            self.geometry("540x240")

    def _copy(self, detail):
        self.clipboard_clear()
        self.clipboard_append(detail)


MODES = {"auto": "Otomatis", "custom": "Pilih node.exe", "portable": "Folder portable"}
HINTS = {
    "auto": "Memakai Node.js yang sudah terpasang di komputer ini. Cocok untuk kebanyakan orang.",
    "custom": "Pilih satu file node.exe tertentu.",
    "portable": "Pilih folder Node.js versi ZIP (folder yang berisi node.exe).",
}
FIELDS = (("exe", "File node.exe"), ("portable_dir", "Folder Node.js portable"),
          ("cache", "Folder cache npm (boleh kosong)"),
          ("global", "Folder paket global npm (boleh kosong)"))


class NodePanel(ctk.CTkFrame):
    """Dipakai oleh Pengaturan dan panduan awal."""
    def __init__(self, master, app, advanced=True):
        super().__init__(master, fg_color="transparent")
        self.app, self.rows = app, {}
        cfg = app.store.node
        self.grid_columnconfigure(0, weight=1)
        self.mode = ctk.CTkSegmentedButton(
            self, values=list(MODES.values()), selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER, command=lambda _: self._mode_changed())
        self.mode.set(MODES[cfg["mode"]])
        self.mode.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.hint = app._label(self, "", 12, color=MUTED)
        self.hint.configure(wraplength=540)
        self.hint.grid(row=1, column=0, columnspan=2, sticky="w", pady=6)
        for i, (key, title) in enumerate(FIELDS if advanced else FIELDS[:2]):
            label = app._label(self, title, 12, color=MUTED)
            label.grid(row=2 + i * 2, column=0, sticky="w")
            saved = [cfg[key], *cfg.get("alternatives", {}).get(key, [])]
            box = ctk.CTkComboBox(self, values=[v for v in dict.fromkeys(saved) if v],
                                  fg_color=CARD, border_color=HOVER)
            box.set(cfg[key])
            box.grid(row=3 + i * 2, column=0, sticky="ew", padx=(0, 8))
            button = ctk.CTkButton(self, text="Pilih…", width=90, fg_color=HOVER,
                                   hover_color=ACCENT_HOVER,
                                   command=lambda k=key: self._browse(k))
            button.grid(row=3 + i * 2, column=1)
            self.rows[key] = (label, box, button)
        self.status = app._label(self, "", 12)
        self.status.configure(wraplength=540)
        self.status.grid(row=10, column=0, columnspan=2, sticky="w", pady=10)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=11, column=0, columnspan=2, sticky="ew")
        actions = [("Periksa", self.test),
                   ("Unduh Node.js", lambda: webbrowser.open(node.DOWNLOAD_URL))]
        if advanced:
            actions.append(("Reset", self.reset))
        for text, command in actions:
            ctk.CTkButton(bar, text=text, width=120, fg_color=HOVER, hover_color=ACCENT_HOVER,
                          command=command).pack(side="left", padx=(0, 8))
        self._mode_changed()

    def _current_mode(self) -> str:
        return next(k for k, v in MODES.items() if v == self.mode.get())

    def _mode_changed(self):
        mode = self._current_mode()
        self.hint.configure(text=HINTS[mode])
        for key, needed in (("exe", "custom"), ("portable_dir", "portable")):
            for widget in self.rows[key]:
                widget.grid() if mode == needed else widget.grid_remove()
        self.test()

    def collect(self) -> dict:
        cfg = dict(self.app.store.node)
        history = dict(cfg.get("alternatives", {}))
        cfg["mode"] = self._current_mode()
        for key, (_, box, _) in self.rows.items():
            cfg[key] = box.get().strip().strip('"')
            values = [*box.cget("values"), cfg[key]]
            history[key] = [v for v in dict.fromkeys(values) if v]
        cfg["alternatives"] = history
        return cfg

    def changed(self) -> bool:
        cfg = self.collect()
        return any(cfg[k] != self.app.store.node[k] for k in ("mode", *dict(FIELDS)))

    def _browse(self, key):
        owner = self.winfo_toplevel()
        if key == "exe":
            chosen = filedialog.askopenfilename(
                parent=owner, title="Pilih node.exe",
                filetypes=[("Node.js", "node.exe"), ("Semua file", "*.*")])
        else:
            chosen = filedialog.askdirectory(parent=owner, title=dict(FIELDS)[key])
        if chosen:
            box = self.rows[key][1]
            chosen = str(Path(chosen))
            box.configure(values=list(dict.fromkeys([*box.cget("values"), chosen])))
            box.set(chosen)
            self.test()

    def _show(self, text, color):
        if self.winfo_exists():
            self.status.configure(text=text, text_color=color)

    def test(self):
        cfg = self.collect()
        self._show("Memeriksa Node.js…", MUTED)

        def done(rows):
            text = "\n".join(f"{'✓' if ok else '✗'} {name}: {info}" for name, ok, info in rows)
            self._show(text, SUCCESS if all(r[1] for r in rows) else DANGER)

        self.app._background(lambda: node.check(cfg), done,
                             lambda e: self._show(friendly(e), DANGER))

    def reset(self):
        self.mode.set(MODES["auto"])
        for _, box, _ in self.rows.values():
            box.set("")
        self._mode_changed()

    def save(self) -> bool:
        cfg = self.collect()
        try:
            if cfg["mode"] != "auto":
                mine = node.chosen(cfg)
                version, why = node.probe(mine) if mine else ("", "Lokasi belum dipilih.")
                if not version:
                    raise OSError(why)
            for key in ("cache", "global"):
                if cfg[key]:
                    node.prepare(cfg[key])
        except OSError as exc:
            self._show(f"✗ Belum disimpan. {friendly(exc)}", DANGER)
            return False
        self.app.store.node = cfg
        self.app._save_config()
        return True
