# Build: py -m PyInstaller FlaxenLauncher.spec
from PyInstaller.utils.hooks import collect_all, collect_data_files

winpty_datas, winpty_bins, winpty_hidden = collect_all("winpty")

a = Analysis(["main.pyw"], datas=[("assets/app.ico", "assets"), *collect_data_files("customtkinter"), *winpty_datas],
             binaries=winpty_bins, hiddenimports=winpty_hidden)
exe = EXE(PYZ(a.pure), a.scripts, a.binaries, a.datas, name="FlaxenLauncher",
          icon="assets/app.ico", console=False)
