"""Sesi terminal di atas pseudo-terminal (ConPTY) + emulator VT, tanpa GUI."""
import os, queue, re, threading
import psutil
import pyte

if os.name == "nt":
    from winpty import PtyProcess
    SHELLS = {"CMD": [os.environ.get("COMSPEC", "cmd.exe")],
              "PowerShell": ["powershell.exe", "-NoLogo"]}
else:  # hanya untuk pengujian di Linux
    from ptyprocess import PtyProcessUnicode as PtyProcess
    SHELLS = {"CMD": ["bash", "--norc", "-i"], "PowerShell": ["sh", "-i"]}
PROMPT = re.compile(r"^(?:PS )?([A-Za-z]:\\[^>]*)>")


class Screen(pyte.Screen):
    """Menyimpan baris yang tergulung keluar layar sebagai scrollback."""
    def __init__(self, cols, rows):
        self.scrolled = []
        super().__init__(cols, rows)

    def index(self):
        top, bottom = self.margins or (0, self.lines - 1)
        if top == 0 and self.cursor.y == bottom:
            self.scrolled.append(self.runs(0))
        super().index()

    def select_graphic_rendition(self, *attrs, private=False):
        if not private:
            super().select_graphic_rendition(*attrs)

    def runs(self, y) -> list:
        """Satu baris sebagai potongan [teks, warna]."""
        out, line = [], self.buffer[y]
        for x in range(self.columns):
            char = line[x]
            if out and out[-1][1] == char.fg:
                out[-1][0] += char.data
            else:
                out.append([char.data, char.fg])
        while out and not out[-1][0].strip():
            out.pop()
        if out:
            out[-1][0] = out[-1][0].rstrip()
        return out


class Session:
    def __init__(self, shell, cwd, env, cols, rows):
        self.shell, self.cwd, self.closed = shell, str(cwd), False
        self.screen = Screen(cols, rows)
        self.screen.write_process_input = self.write  # jawab query posisi kursor
        self.stream = pyte.Stream(self.screen)
        self.output = queue.Queue(maxsize=256)  # dibatasi agar memori aman
        self.pty = PtyProcess.spawn(SHELLS[shell], cwd=self.cwd,
                                    env=env or dict(os.environ), dimensions=(rows, cols))
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            while not self.closed:
                data = self.pty.read(4096)
                while data and not self.closed:
                    try:
                        self.output.put(data, timeout=0.2)
                        break
                    except queue.Full:
                        pass
        except (EOFError, OSError, ValueError):
            pass

    def pump(self, budget=32768) -> bool:
        total = 0
        while total < budget and not self.output.empty():
            data = self.output.get_nowait()
            total += len(data)
            try:
                self.stream.feed(data)
            except Exception:  # sequence tak dikenal: reset parser saja
                self.stream = pyte.Stream(self.screen)
        return total > 0

    def alive(self) -> bool:
        return not self.closed and self.pty.isalive()

    def children(self) -> list:
        try:
            return psutil.Process(self.pty.pid).children(recursive=True) if self.alive() else []
        except psutil.Error:
            return []

    def write(self, text):
        try:
            if self.alive():
                self.pty.write(text)
        except (OSError, EOFError):
            pass

    def resize(self, cols, rows):
        if self.alive() and (cols, rows) != (self.screen.columns, self.screen.lines):
            self.screen.resize(rows, cols)
            self.screen.ensure_hbounds()
            self.screen.ensure_vbounds()  # pyte tidak menjepit kursor saat mengecil
            self.pty.setwinsize(rows, cols)

    def kill_children(self):
        for process in self.children():
            try:
                process.kill()
            except psutil.Error:
                pass

    def close(self):
        self.kill_children()
        self.closed = True
        try:
            self.pty.terminate(force=True)
        except (OSError, EOFError):
            pass
