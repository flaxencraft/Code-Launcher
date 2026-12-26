"""Panel terminal terintegrasi."""
from pathlib import Path
from tkinter import TclError, Text, font as tkfont, messagebox
import customtkinter as ctk
from . import node
from .terminal import PROMPT, SHELLS, Session
from .ui import ACCENT, ACCENT_HOVER, CARD, DANGER, HOVER, MUTED, SUCCESS, TEXT

WARN = "#E5C07B"
PALETTE = {"default": TEXT, "black": "#6B7080", "red": DANGER, "green": SUCCESS, "brown": WARN,
           "blue": "#6CA8FF", "magenta": "#C792EA", "cyan": "#5CCFE6", "white": TEXT}
KEYS = {"Return": "\r", "BackSpace": "\x7f", "Tab": "\t", "Escape": "\x1b", "Up": "\x1b[A",
        "Down": "\x1b[B", "Right": "\x1b[C", "Left": "\x1b[D", "Home": "\x1b[H",
        "End": "\x1b[F", "Delete": "\x1b[3~"}


class TerminalPanel(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, fg_color="transparent")
        self.app, self.session, self.project = app, None, None
        self.history, self.index, self.ticks, self._resize = [], 0, 0, None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self._small(top, "← Kembali", self.back).pack(side="left")
        self.shell = ctk.CTkSegmentedButton(top, values=list(SHELLS), selected_color=ACCENT,
                                            selected_hover_color=ACCENT_HOVER,
                                            command=lambda _: self.restart())
        self.shell.set("CMD")
        self.shell.pack(side="left", padx=10)
        self.state = app._label(top, "", 12)
        self.state.pack(side="right")
        self.info = app._label(self, "", 12, color=MUTED)
        self.info.grid(row=1, column=0, columnspan=2, sticky="w", pady=6)
        self.switch = self._small(self, "", self.restart)

        self.out = Text(self, bg="#111216", fg=TEXT, font=("Consolas", 11), wrap="none", bd=0,
                        highlightthickness=1, highlightbackground=HOVER, highlightcolor=ACCENT,
                        selectbackground=ACCENT, padx=10, pady=8, state="disabled", width=1, height=1)
        self.out.grid(row=3, column=0, sticky="nsew")
        bar = ctk.CTkScrollbar(self, command=self.out.yview)
        bar.grid(row=3, column=1, sticky="ns")
        self.out.configure(yscrollcommand=bar.set)
        for name, color in PALETTE.items():
            self.out.tag_configure(name, foreground=color)
        self.out.tag_configure("cursor", background=MUTED, foreground="#111216")
        self.out.mark_set("live", "1.0")
        self.out.mark_gravity("live", "left")
        self.out.bind("<Key>", self._key)
        self.out.bind("<Button-1>", lambda _: self.out.focus_set())
        self.out.bind("<Configure>", self._on_resize)

        tools = ctk.CTkFrame(self, fg_color="transparent")
        tools.grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
        actions = (("Clear", self.clear), ("Restart", self.restart), ("Stop", self.stop_process),
                   ("Copy", self.copy), ("Paste", self.paste),
                   ("Ke bawah", lambda: self.out.see("end")), ("Tutup sesi", self.close_session))
        for column, (text, command) in enumerate(actions):
            tools.grid_columnconfigure(column, weight=1, uniform="tool")
            self._small(tools, text, command).grid(row=0, column=column, sticky="ew", padx=2)

        self.entry = ctk.CTkEntry(self, height=36, font=("Consolas", 13), fg_color=CARD,
                                  border_color=HOVER, placeholder_text="Ketik command lalu Enter")
        self.entry.grid(row=5, column=0, columnspan=2, sticky="ew")
        self.entry.bind("<Return>", self._submit)
        self.entry.bind("<Up>", lambda _: self._recall(-1))
        self.entry.bind("<Down>", lambda _: self._recall(1))
        self.entry.bind("<Control-c>", lambda _: None if self.entry.select_present() else self.send("\x03"))
        self._tick()

    def _small(self, master, text, command):
        return ctk.CTkButton(master, text=text, command=command, width=70, height=30,
                             corner_radius=9, fg_color=CARD, hover_color=HOVER)

    # ---------- Sesi ----------
    def start(self):
        self.stop_session()
        self._wipe()
        self.project = self.app.shown
        cwd = self.project or Path.cwd()
        if not cwd.is_dir():
            messagebox.showerror("Terminal", f"Project dihapus atau tidak dapat diakses:\n{cwd}")
            return
        self.update_idletasks()
        try:
            self.session = Session(self.shell.get(), cwd, node.environment(self.app.store.node),
                                   *self._size())
        except Exception as exc:
            error = OSError("Terminal gagal dibuka. Coba shell lain (CMD/PowerShell).")
            error.__cause__ = exc
            self.app._fail(error)

    def stop_session(self):
        if self.session:
            self.session.close()
            self.session = None

    def confirm(self, action="Tindakan ini") -> bool:
        return not (self.session and self.session.children()) or messagebox.askyesno(
            "Proses masih berjalan", f"{action} akan menghentikan proses yang berjalan. Lanjutkan?",
            default="no")

    def restart(self):
        if self.confirm("Membuka sesi baru"):
            self.start()
        elif self.session:
            self.shell.set(self.session.shell)

    def close_session(self):
        if self.confirm("Menutup sesi"):
            self.stop_session()
            self._wipe()
            self.back()

    def back(self):
        self.grid_remove()
        self.app.main_frame.grid()

    def stop_process(self):
        """Ctrl+C dulu; tawarkan paksa berhenti jika proses mengabaikannya. Shell tetap hidup."""
        session = self.session
        if not session:
            return
        before = {p.pid for p in session.children()}
        session.write("\x03")

        def verify():
            if (before & {p.pid for p in session.children()} and messagebox.askyesno(
                    "Stop Process", "Proses belum berhenti. Paksa hentikan?")):
                session.kill_children()

        self.after(2000, verify)

    # ---------- Input ----------
    def send(self, data):
        if self.session:
            self.session.write(data)
            self.out.see("end")
        return "break"

    def _submit(self, _event):
        line = self.entry.get()
        # Input untuk program yang berjalan (mis. password) tidak masuk riwayat.
        if line.strip() and self.session and not self.session.children():
            self.history.append(line)
        self.index = len(self.history)
        self.entry.delete(0, "end")
        return self.send(line + "\r")

    def _recall(self, step):
        if self.history:
            self.index = min(max(self.index + step, 0), len(self.history))
            self.entry.delete(0, "end")
            if self.index < len(self.history):
                self.entry.insert(0, self.history[self.index])
        return "break"

    def _key(self, event):
        ctrl, key = event.state & 4, event.keysym.lower()
        if ctrl and key == "c" and self.out.tag_ranges("sel"):
            self.copy()
        elif ctrl and key == "v":
            self.paste()
        elif data := KEYS.get(event.keysym, event.char):
            self.send(data)
        return "break"

    def copy(self):
        chosen = self.out.tag_ranges("sel")
        self.clipboard_clear()
        self.clipboard_append(self.out.get(*chosen) if chosen else self.out.get("1.0", "end-1c"))

    def paste(self):
        try:
            text = self.clipboard_get()
        except TclError:
            return
        # Tidak langsung dijalankan: masuk ke kotak input dulu.
        joiner = " & " if self.shell.get() == "CMD" else "; "
        self.entry.insert("insert", joiner.join(text.strip().splitlines()))
        self.entry.focus_set()

    # ---------- Tampilan ----------
    def _wipe(self):
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.mark_set("live", "1.0")
        self.out.configure(state="disabled")

    def clear(self):
        if self.session:
            screen = self.session.screen
            for y in range(screen.cursor.y):  # posisi kursor tetap sinkron dengan ConPTY
                screen.buffer[y].clear()
            screen.scrolled.clear()
        self._wipe()
        self.render()

    def _line(self, runs):
        for text, color in runs:
            tag = color.replace("bright", "")
            if tag not in PALETTE and len(tag) == 6:
                self.out.tag_configure(tag, foreground="#" + tag)
            self.out.insert("end", text, tag)
        self.out.insert("end", "\n")

    def render(self):
        if not self.session:
            return
        screen, out = self.session.screen, self.out
        follow = out.yview()[1] >= 0.999
        out.configure(state="normal")
        out.delete("live", "end")
        for runs in screen.scrolled:
            self._line(runs)
        screen.scrolled.clear()
        out.mark_set("live", "end-1c")
        rows = [screen.runs(y) for y in range(screen.lines)]
        cy, cx = screen.cursor.y, screen.cursor.x
        last = max([cy] + [y for y, runs in enumerate(rows) if runs])
        first = 0
        while out.compare("live", "==", "1.0") and first < cy and not rows[first]:
            first += 1
        for y in range(first, last + 1):
            runs, start = rows[y], out.index("end-1c")
            if y == cy:
                pad = cx + 1 - sum(len(t) for t, _ in runs)
                runs = runs + [[" " * max(pad, 0), "default"]]
            self._line(runs)
            if y == cy:
                out.tag_add("cursor", f"{start}+{cx}c")
        excess = int(out.index("live").split(".")[0]) - 2000
        if excess > 0:
            out.delete("1.0", f"{excess + 1}.0")
        out.configure(state="disabled")
        if follow:
            out.see("end")

    def _size(self):
        face = tkfont.Font(font=self.out.cget("font"))
        width, height = self.out.winfo_width(), self.out.winfo_height()
        if width < 100 or height < 100:
            return 80, 24
        return (max(40, (width - 24) // face.measure("0")),
                max(10, (height - 18) // face.metrics("linespace")))

    def _on_resize(self, _event):
        if self._resize:
            self.after_cancel(self._resize)

        def apply():
            if self.session and self.winfo_ismapped():
                self.session.resize(*self._size())
                self.render()

        self._resize = self.after(200, apply)

    def _tick(self):
        session = self.session
        if session and session.pump():
            self.render()
        self.ticks += 1
        if self.ticks % 10 == 0:
            self._status()
        self.after(40, self._tick)

    def _status(self):
        session, shown = self.session, self.app.shown
        if not session:
            self.state.configure(text="● Tidak ada sesi", text_color=MUTED)
        elif not session.alive():
            self.state.configure(text="● Sesi berakhir", text_color=MUTED)
        elif session.children():
            self.state.configure(text="● Proses berjalan", text_color=WARN)
        else:
            self.state.configure(text="● Siap", text_color=SUCCESS)
        if session:
            line = "".join(t for t, _ in session.screen.runs(session.screen.cursor.y))
            found = PROMPT.match(line)
            name = self.project.name if self.project else "belum ada project aktif"
            gone = "" if Path(session.cwd).is_dir() else "  •  FOLDER AWAL TIDAK DAPAT DIAKSES"
            self.info.configure(
                text=f"Project: {name}  •  {session.shell}\n{found[1] if found else session.cwd}{gone}",
                text_color=DANGER if gone else MUTED)
        if shown and shown != self.project:
            self.switch.configure(text=f"Buka terminal baru di {shown.name}")
            self.switch.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 6))
        else:
            self.switch.grid_remove()
