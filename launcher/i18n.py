"""Teks antarmuka dua bahasa (tanpa GUI).

Pakai t("kunci", nama=nilai). Hasilnya string biasa yang mengingat kuncinya,
sehingga retranslate() bisa mengganti bahasa widget yang sedang tampil.
Teks baru cukup ditambahkan di STRINGS dengan urutan (English, Indonesia).
"""
import logging

DEFAULT_LANGUAGE = "en"
LANGUAGES = {"en": "English", "id": "Bahasa Indonesia"}  # urutan = kolom STRINGS
_language = DEFAULT_LANGUAGE

STRINGS = {
    # ---------- Jendela utama ----------
    "main.title": ("Open your project", "Buka project Anda"),
    "main.subtitle": ("Choose a folder, then open it in Visual Studio Code.",
                      "Pilih folder, lalu buka di Visual Studio Code."),
    "main.project_name": ("Project Name", "Nama Project"),
    "main.project_path": ("Project Path", "Lokasi Project"),
    "main.no_project": ("No project yet", "Belum ada project"),
    "main.start_hint": ("Click “Select Project Folder” to start.",
                        "Klik “Pilih Folder Project” untuk memulai."),
    "main.select_folder": ("Select Project Folder", "Pilih Folder Project"),
    "main.open_vscode": ("Open in VS Code", "Buka di VS Code"),
    "main.pick_project": ("Select a project folder", "Pilih folder project"),
    "stat.files": ("Files", "Jumlah File"),
    "stat.folders": ("Folders", "Jumlah Folder"),
    "stat.access": ("Access", "Status Akses"),
    "stat.modified": ("Last Modified", "Terakhir Diubah"),
    "access.ok": ("Accessible", "Dapat diakses"),
    "access.denied": ("Not accessible", "Tidak dapat diakses"),
    "access.unavailable": ("Unavailable", "Tidak tersedia"),
    "project.type": ("Project Type: {kind}", "Jenis Project: {kind}"),
    "project.folder": ("Folder", "Folder"),
    "favorite.off": ("☆ Favorite", "☆ Favorit"),
    "favorite.on": ("★ Favorite", "★ Favorit"),
    "date.format": ("{day} {month} {year}, {time}", "{day} {month} {year}, {time}"),
    "month.1": ("Jan", "Jan"), "month.2": ("Feb", "Feb"), "month.3": ("Mar", "Mar"),
    "month.4": ("Apr", "Apr"), "month.5": ("May", "Mei"), "month.6": ("Jun", "Jun"),
    "month.7": ("Jul", "Jul"), "month.8": ("Aug", "Agu"), "month.9": ("Sep", "Sep"),
    "month.10": ("Oct", "Okt"), "month.11": ("Nov", "Nov"), "month.12": ("Dec", "Des"),

    # ---------- Status ----------
    "status.ready": ("Ready.", "Siap."),
    "status.scanning_folder": ("Scanning folder…", "Memindai folder…"),
    "status.opening": ("Opening Visual Studio Code…", "Membuka Visual Studio Code…"),
    "status.opened": ("{name} opened in VS Code.", "{name} dibuka di VS Code."),
    "status.project_ready": ("Project is ready to open.", "Project siap dibuka."),
    "status.settings_reset": ("Settings were reset.", "Pengaturan dikembalikan ke awal."),
    "startup.default_missing": ("Default project folder is unavailable: {folder}",
                                "Folder project default tidak tersedia: {folder}"),
    "startup.node_missing": ("Node.js not found. Open Settings > Node.js.",
                             "Node.js tidak ditemukan. Buka Pengaturan > Node.js."),
    "startup.node_fallback": ("{warning} Using {source} for now.",
                              "{warning} Sementara memakai {source}."),

    # ---------- Sidebar ----------
    "sidebar.search": ("Search projects…", "Cari project…"),
    "tab.discovered": ("Discovered", "Ditemukan"),
    "tab.recent": ("Recent", "Terbaru"),
    "tab.favorites": ("Favorites", "Favorit"),
    "empty.discovered": ("Add a location, then click Scan Projects.",
                         "Tambahkan lokasi, lalu klik Pindai Project."),
    "empty.recent": ("Projects you open appear here.", "Project yang dibuka muncul di sini."),
    "empty.favorites": ("Mark a project with the ☆ button.", "Tandai project dengan tombol ☆."),
    "search.none": ("No matches.", "Tidak ada yang cocok."),
    "search.more": ("+{count} more, use search.", "+{count} lainnya, gunakan pencarian."),
    "settings.title": ("Settings", "Pengaturan"),

    # ---------- Riwayat dan daftar ----------
    "history.title": ("Recent Projects", "Project Terbaru"),
    "history.clear": ("Clear history", "Hapus riwayat"),
    "history.empty": ("History is already empty.", "Riwayat sudah kosong."),
    "history.confirm": ("Clear all Recent Projects?\nThe original folders are not deleted.",
                        "Hapus semua riwayat project terbaru?\nFolder asli tidak ikut terhapus."),
    "history.cleared": ("History cleared.", "Riwayat dihapus."),
    "list.remove": ("Remove from list", "Hapus dari daftar"),
    "list.select_first": ("Select a project first.", "Pilih project terlebih dahulu."),
    "list.remove_confirm": (
        "{path}\n\nRemove from the list? The original folder will not be deleted.",
        "{path}\n\nHapus dari daftar? Folder asli tidak akan dihapus."),
    "list.removed": ("Removed from the list. The original folder is still there.",
                     "Dihapus dari daftar. Folder asli tetap ada."),
    "missing.title": ("Folder not found", "Folder tidak ditemukan"),
    "missing.status": ("Folder not found.", "Folder tidak ditemukan."),
    "missing.forget_recent": ("{path}\n\nRemove from Recent Projects?",
                              "{path}\n\nHapus dari riwayat project terbaru?"),
    "missing.forget": (
        "{path}\n\nRemove from the project list?\n"
        "Choose No if the drive is just not connected.",
        "{path}\n\nHapus dari daftar project?\n"
        "Pilih No/Tidak jika drive sedang tidak terpasang."),

    # ---------- Membuat dan menghapus folder ----------
    "create.title": ("Create Project Folder", "Buat Folder Project"),
    "create.pick_parent": ("Select the parent folder", "Pilih folder induk"),
    "create.prompt": ("New folder name:", "Nama folder baru:"),
    "create.done": ("Folder created:\n{path}", "Folder dibuat:\n{path}"),
    "dialog.ok": ("Ok", "Oke"),
    "dialog.cancel": ("Cancel", "Batal"),
    "delete.title": ("Delete Project Folder", "Hapus Folder Project"),
    "delete.close_terminal": ("Close the terminal session in this folder first.",
                              "Tutup dulu sesi terminal di folder ini."),
    "delete.confirm_title": ("PERMANENTLY delete folder", "Hapus folder PERMANEN"),
    "delete.confirm": (
        "Name: {name}\nLocation: {path}\n\nThe folder and ALL its contents will be "
        "permanently deleted (not sent to the Recycle Bin). Continue?",
        "Nama: {name}\nLokasi: {path}\n\nFolder dan SELURUH isinya akan dihapus "
        "permanen (tidak masuk Recycle Bin). Lanjutkan?"),
    "delete.progress": ("Deleting folder…", "Menghapus folder…"),
    "delete.status": ("Folder deleted.", "Folder dihapus."),
    "delete.done": ("Folder deleted:\n{path}", "Folder dihapus:\n{path}"),
    "folder.invalid_name": ("Not a valid Windows folder name: {name}",
                            "Nama folder tidak valid di Windows: {name}"),
    "folder.parent_missing": ("Parent folder not found.", "Folder induk tidak ditemukan."),
    "folder.name_used": ("Name already in use:\n{path}", "Nama sudah digunakan:\n{path}"),
    "delete.not_found": ("Folder not found.", "Folder tidak ditemukan."),
    "delete.link": ("Symlinks and junctions can't be deleted from here.",
                    "Symlink/junction tidak boleh dihapus dari sini."),
    "delete.system": ("Drive roots and system folders can't be deleted.",
                      "Root drive dan folder sistem tidak boleh dihapus."),
    "delete.protected": ("Refused: this folder contains a protected location:\n{item}",
                         "Ditolak: folder ini berisi lokasi yang dilindungi:\n{item}"),
    "delete.incomplete": (
        "Deletion did not finish; some contents may already be gone.\n{error}",
        "Penghapusan tidak selesai, sebagian isi mungkin sudah hilang.\n{error}"),

    # ---------- Pemindaian ----------
    "scan.title": ("Scan Projects", "Pindai Project"),
    "scan.add_location": ("Add Scan Location", "Tambah Lokasi Scan"),
    "scan.busy": ("Scanning…", "Memindai…"),
    "scan.progress": ("Scanning… folders checked: {folders}, projects found: {projects}",
                      "Memindai… {folders} folder diperiksa, {projects} project ditemukan"),
    "scan.no_location": ("Add or enable a location with Add Scan Location.",
                         "Tambahkan atau aktifkan lokasi lewat Tambah Lokasi Scan."),
    "scan.done": ("Scan finished. Projects found: {count}.",
                  "Scan selesai: {count} project ditemukan."),
    "scan.missing": ("Unavailable locations:\n{locations}",
                     "Lokasi tidak tersedia:\n{locations}"),
    "location.pick": ("Select a location to scan", "Pilih lokasi scan"),
    "location.rejected_title": ("Location rejected", "Lokasi ditolak"),
    "location.system": ("System folders are not scanned.", "Folder sistem tidak dipindai."),
    "location.drive_title": ("Scan the whole drive?", "Pindai seluruh drive?"),
    "location.drive": ("{path} is a whole drive and may take a long time. Add it?",
                       "{path} adalah seluruh drive dan bisa lama. Tambahkan?"),

    # ---------- Pengaturan ----------
    "settings.tab_general": ("General", "Umum"),
    "settings.tab_node": ("Node.js", "Node.js"),
    "settings.tab_project": ("Project", "Project"),
    "settings.language": ("Language", "Bahasa"),
    "settings.save_close": ("Save & Close", "Simpan & Tutup"),
    "settings.saved": ("Settings saved.", "Pengaturan disimpan."),
    "settings.save_failed": ("Settings could not be saved.\n\n{reason}",
                             "Pengaturan tidak dapat disimpan.\n\n{reason}"),
    "settings.scan_on_start": ("Scan projects when the app opens",
                               "Pindai project saat aplikasi dibuka"),
    "settings.scan_on_start_note": (
        "The project list is refreshed every time the app opens.",
        "Daftar project diperbarui otomatis setiap kali aplikasi dibuka."),
    "settings.open_data": ("Open app data folder", "Buka folder data aplikasi"),
    "settings.data_note": ("Settings and logs are stored in:\n{path}",
                           "Pengaturan dan log disimpan di:\n{path}"),
    "settings.wizard": ("Run the setup guide again", "Jalankan panduan awal lagi"),
    "settings.wizard_note": ("Repeat the Node.js and project folder setup.",
                             "Ulangi langkah pengaturan Node.js dan folder project."),
    "settings.reset": ("Reset settings", "Reset pengaturan"),
    "settings.reset_confirm": ("Reset settings to their defaults?",
                               "Kembalikan pengaturan ke awal?"),
    "settings.reset_note": (
        "Node.js, the default folder, and scan depth return to their defaults. "
        "The project list, favorites, and language are kept.",
        "Node.js, folder default, dan kedalaman kembali ke awal. "
        "Daftar project, favorit, dan bahasa tetap ada."),
    "settings.restore": ("Restore initial configuration", "Pulihkan konfigurasi awal"),
    "settings.restore_note": (
        "Clears scan locations, the project list, favorites, and history, and switches "
        "back to English. Your actual folders are not touched.",
        "Kosongkan lokasi scan, daftar project, favorit, dan riwayat, serta kembali ke "
        "bahasa Inggris. Folder asli Anda tidak disentuh."),
    "settings.restore_confirm": (
        "All lists in the app will be emptied. Your folders are not deleted. Continue?",
        "Semua daftar di aplikasi akan dikosongkan. Folder asli tidak dihapus. Lanjutkan?"),
    "settings.choose_default": ("Choose default project folder…",
                                "Pilih folder project default…"),
    "settings.pick_default": ("Select the default project folder",
                              "Pilih folder project default"),
    "settings.default_note": (
        "The parent folder that holds your projects, e.g. Minecraft Bedrock add-ons.",
        "Folder induk berisi project Anda, mis. addon Minecraft Bedrock."),
    "settings.default_folder": ("Default folder: {folder}", "Folder default: {folder}"),
    "settings.not_chosen": ("not chosen", "belum dipilih"),
    "settings.rescan": ("Rescan", "Pindai ulang"),
    "settings.depth": ("Subfolder depth", "Kedalaman subfolder"),
    "settings.depth_hint": ("Click Rescan to apply the depth.",
                            "Klik Pindai ulang untuk menerapkan kedalaman."),
    "settings.restore_hidden": ("Restore hidden projects ({count})",
                                "Pulihkan project tersembunyi ({count})"),
    "settings.no_location": ("No scan locations yet.", "Belum ada lokasi scan."),
    "settings.remove": ("Remove", "Hapus"),
    "settings.remove_title": ("Remove location", "Hapus lokasi"),
    "settings.remove_confirm": (
        "{path}\n\nRemove from the scan list? The original folder is not deleted.",
        "{path}\n\nHapus dari daftar scan? Folder asli tidak ikut terhapus."),

    # ---------- Dialog error ----------
    "error.close": ("Close", "Tutup"),
    "error.details": ("Technical details", "Detail teknis"),
    "error.copy_details": ("Copy details", "Salin detail"),
    "error.not_found": (
        "File or folder not found. Make sure the drive is connected "
        "and the location has not been moved.",
        "File atau folder tidak ditemukan. Pastikan drive masih terpasang "
        "dan lokasinya belum dipindah."),
    "error.permission": (
        "Access denied. Close any program that is using the file, or choose another location.",
        "Akses ditolak. Tutup program yang sedang memakai file tersebut, "
        "atau pilih lokasi lain."),
    "error.file_operation": (
        "The file operation failed. Check the storage space and drive, then try again.",
        "Operasi file gagal. Periksa ruang penyimpanan dan drive, lalu coba lagi."),
    "error.unexpected": (
        "An unexpected error occurred. Try again, or see Technical details.",
        "Terjadi kesalahan tak terduga. Coba ulangi, atau lihat Detail teknis."),
    "error.folder_access": ("The folder can't be accessed. Check its permissions:\n{path}",
                            "Folder tidak dapat diakses. Periksa izinnya:\n{path}"),
    "error.folder_missing": ("Folder not found:\n{path}", "Folder tidak ditemukan:\n{path}"),
    "config.damaged": (
        "The settings file is damaged or unreadable, so the default settings are used.",
        "File pengaturan rusak atau tidak bisa dibaca, jadi pengaturan awal dipakai."),
    "config.backup": ("Copy of the old file:\n{path}", "Salinan file lama:\n{path}"),
    "fatal.missing": (
        "Application components are not installed.\n\nRun this in the project folder:\n"
        "py -m pip install -r requirements.txt\n\nDetail: {detail}",
        "Komponen aplikasi belum terpasang.\n\nJalankan di folder project:\n"
        "py -m pip install -r requirements.txt\n\nDetail: {detail}"),
    "fatal.start": ("The application failed to start.\n\nDetail: {detail}\nLog: {log}",
                    "Aplikasi gagal dijalankan.\n\nDetail: {detail}\nLog: {log}"),

    # ---------- VS Code ----------
    "vscode.no_command": (
        "The 'code' command was not found.\n\nInstall Visual Studio Code with the "
        "'Add to PATH' option, then reopen Flaxen Launcher.",
        "Command 'code' tidak ditemukan.\n\nPasang Visual Studio Code dan aktifkan opsi "
        "'Add to PATH', lalu buka ulang Flaxen Launcher."),
    "vscode.folder_gone": ("The project folder no longer exists:\n{path}",
                           "Folder project sudah tidak ada:\n{path}"),
    "vscode.run_failed": (
        "Could not run VS Code. Try opening VS Code manually, "
        "then try again from Flaxen Launcher.",
        "Gagal menjalankan VS Code. Coba buka VS Code secara manual, "
        "lalu ulangi dari Flaxen Launcher."),
    "vscode.exit_code": ("VS Code failed to open (code {code}).\n{detail}",
                         "VS Code gagal dibuka (kode {code}).\n{detail}"),

    # ---------- Node.js ----------
    "node.mode_auto": ("Automatic", "Otomatis"),
    "node.mode_custom": ("Choose node.exe", "Pilih node.exe"),
    "node.mode_portable": ("Portable folder", "Folder portable"),
    "node.hint_auto": (
        "Uses the Node.js already installed on this computer. Best for most people.",
        "Memakai Node.js yang sudah terpasang di komputer ini. "
        "Cocok untuk kebanyakan orang."),
    "node.hint_custom": ("Choose one specific node.exe file.",
                         "Pilih satu file node.exe tertentu."),
    "node.hint_portable": (
        "Choose a Node.js folder from the ZIP release (the folder that contains node.exe).",
        "Pilih folder Node.js versi ZIP (folder yang berisi node.exe)."),
    "node.field_exe": ("node.exe file", "File node.exe"),
    "node.field_portable_dir": ("Portable Node.js folder", "Folder Node.js portable"),
    "node.field_cache": ("npm cache folder (optional)", "Folder cache npm (boleh kosong)"),
    "node.field_global": ("Global npm package folder (optional)",
                          "Folder paket global npm (boleh kosong)"),
    "node.browse": ("Browse…", "Pilih…"),
    "node.all_files": ("All files", "Semua file"),
    "node.check": ("Check", "Periksa"),
    "node.download": ("Download Node.js", "Unduh Node.js"),
    "node.reset": ("Reset", "Reset"),
    "node.checking": ("Checking Node.js…", "Memeriksa Node.js…"),
    "node.not_chosen": ("No location chosen.", "Lokasi belum dipilih."),
    "node.not_saved": ("✗ Not saved. {reason}", "✗ Belum disimpan. {reason}"),
    "node.source_custom": ("Your chosen file", "File pilihan Anda"),
    "node.source_portable": ("Portable Node.js", "Node.js portable"),
    "node.source_path": ("System PATH", "PATH sistem"),
    "node.source_windows": ("Windows installation", "Instalasi Windows"),
    "node.exit_code": ("code {code}", "kode {code}"),
    "node.file_missing": ("File not found.", "File tidak ditemukan."),
    "node.wrong_name": ("Choose a file named node.exe.", "Pilih file bernama node.exe."),
    "node.cannot_run": (
        "The file can't run (damaged or not compatible with this computer).",
        "File tidak bisa dijalankan (rusak atau tidak cocok dengan komputer ini)."),
    "node.invalid": ("This file is not a valid Node.js.", "File ini bukan Node.js yang valid."),
    "node.unusable": ("Your chosen Node.js can't be used. {why}",
                      "Node.js pilihan Anda tidak bisa dipakai. {why}"),
    "node.your_choice": ("Your choice", "Pilihan Anda"),
    "node.missing": ("Not found yet. Install Node.js or choose its location.",
                     "Belum ditemukan. Pasang Node.js atau pilih lokasinya."),
    "node.location": ("Location", "Lokasi"),
    "node.npm_missing": ("Not found next to this Node.js.",
                         "Tidak ditemukan di samping Node.js ini."),
    "node.npm_failed": ("Failed to run: {error}", "Gagal dijalankan: {error}"),
    "node.cache_folder": ("Cache folder", "Folder cache"),
    "node.global_folder": ("Global package folder", "Folder paket global"),
    "node.not_writable": ("Can't write to: {folder}", "Tidak bisa ditulisi: {folder}"),
    "node.need_absolute": (
        "The folder path must be complete, e.g. starting with a drive letter.",
        "Lokasi folder harus lengkap, mis. diawali huruf drive."),

    # ---------- Panduan awal ----------
    "wizard.title": ("Setup Guide", "Panduan Awal"),
    "wizard.step": ("Step {number} of {total}: {name}", "Langkah {number} dari {total}: {name}"),
    "wizard.step_welcome": ("Welcome", "Selamat datang"),
    "wizard.step_node": ("Node.js", "Node.js"),
    "wizard.step_folder": ("Project folder", "Folder project"),
    "wizard.step_done": ("Done", "Selesai"),
    "wizard.next": ("Next", "Lanjut"),
    "wizard.back": ("Back", "Kembali"),
    "wizard.finish": ("Finish", "Selesai"),
    "wizard.skip": ("Skip guide", "Lewati panduan"),
    "wizard.intro": (
        "Flaxen Launcher helps you find project folders (for example, Minecraft Bedrock "
        "add-ons), open them in Visual Studio Code, and run commands in the built-in terminal.",
        "Flaxen Launcher membantu Anda menemukan folder project (misalnya addon Minecraft "
        "Bedrock), membukanya di Visual Studio Code, dan menjalankan perintah lewat terminal "
        "bawaan."),
    "wizard.vscode_found": ("Visual Studio Code: installed.",
                            "Visual Studio Code: sudah terpasang."),
    "wizard.vscode_missing": (
        "Visual Studio Code: not found. Install it with the 'Add to PATH' option "
        "so that the Open in VS Code button works.",
        "Visual Studio Code: belum ditemukan. Pasang dengan opsi 'Add to PATH' "
        "agar tombol Buka di VS Code bekerja."),
    "wizard.later": ("Every choice in this guide can be changed later in Settings.",
                     "Semua pilihan di panduan ini bisa diubah nanti lewat Pengaturan."),
    "wizard.node_help": (
        "Node.js is needed to run project commands (npm). If it isn't installed, click "
        "Download Node.js, install it, then click Check. You can also continue and set it "
        "up later.",
        "Node.js dibutuhkan untuk menjalankan perintah project (npm). Jika belum terpasang, "
        "klik Unduh Node.js, pasang, lalu klik Periksa. Anda juga boleh melanjutkan dan "
        "mengaturnya nanti."),
    "wizard.folder_help": (
        "Choose the parent folder that holds your projects. Each subfolder inside it "
        "appears as a project. You can skip this.",
        "Pilih folder induk tempat project Anda berada. Setiap subfolder di dalamnya akan "
        "muncul sebagai project. Boleh dilewati."),
    "wizard.folder_selected": ("Selected folder: {folder}", "Folder dipilih: {folder}"),
    "wizard.none": ("none", "belum ada"),
    "wizard.choose_folder": ("Choose folder…", "Pilih folder…"),
    "wizard.node_found": ("Node.js: {version} ({source})\n{exe}",
                          "Node.js: {version} ({source})\n{exe}"),
    "wizard.node_missing": ("Node.js: not found (set it up later in Settings).",
                            "Node.js: belum ditemukan (atur nanti di Pengaturan)."),
    "wizard.folder": ("Project folder: {folder}", "Folder project: {folder}"),

    # ---------- Terminal ----------
    "terminal.title": ("Terminal", "Terminal"),
    "terminal.back": ("← Back", "← Kembali"),
    "terminal.clear": ("Clear", "Bersihkan"),
    "terminal.restart": ("Restart", "Mulai ulang"),
    "terminal.stop": ("Stop", "Hentikan"),
    "terminal.copy": ("Copy", "Salin"),
    "terminal.paste": ("Paste", "Tempel"),
    "terminal.bottom": ("To bottom", "Ke bawah"),
    "terminal.end": ("End session", "Tutup sesi"),
    "terminal.placeholder": ("Type a command, then press Enter", "Ketik command lalu Enter"),
    "terminal.project_missing": ("The project was deleted or can't be accessed:\n{path}",
                                 "Project dihapus atau tidak dapat diakses:\n{path}"),
    "terminal.failed": ("The terminal failed to open. Try another shell (CMD/PowerShell).",
                        "Terminal gagal dibuka. Coba shell lain (CMD/PowerShell)."),
    "terminal.running_title": ("A process is still running", "Proses masih berjalan"),
    "terminal.confirm_quit": (
        "Closing the application will stop the running process. Continue?",
        "Menutup aplikasi akan menghentikan proses yang berjalan. Lanjutkan?"),
    "terminal.confirm_new": (
        "Opening a new session will stop the running process. Continue?",
        "Membuka sesi baru akan menghentikan proses yang berjalan. Lanjutkan?"),
    "terminal.confirm_end": (
        "Ending the session will stop the running process. Continue?",
        "Menutup sesi akan menghentikan proses yang berjalan. Lanjutkan?"),
    "terminal.stop_title": ("Stop Process", "Hentikan Proses"),
    "terminal.stop_force": ("The process has not stopped. Force it to stop?",
                            "Proses belum berhenti. Paksa hentikan?"),
    "terminal.no_session": ("● No session", "● Tidak ada sesi"),
    "terminal.ended": ("● Session ended", "● Sesi berakhir"),
    "terminal.busy": ("● Process running", "● Proses berjalan"),
    "terminal.ready": ("● Ready", "● Siap"),
    "terminal.info": ("Project: {name}  •  {shell}\n{cwd}{warning}",
                      "Project: {name}  •  {shell}\n{cwd}{warning}"),
    "terminal.no_project": ("no active project", "belum ada project aktif"),
    "terminal.folder_gone": ("  •  STARTING FOLDER IS NOT ACCESSIBLE",
                             "  •  FOLDER AWAL TIDAK DAPAT DIAKSES"),
    "terminal.open_new": ("Open a new terminal in {name}", "Buka terminal baru di {name}"),
}


class Translated(str):
    """String yang bisa dibuat ulang dalam bahasa yang sedang aktif."""
    def __new__(cls, render):
        value = super().__new__(cls, render())
        value._render = render
        return value

    def current(self) -> "Translated":
        return Translated(self._render)


def current(value):
    """Nilai dalam bahasa aktif; selain Translated dikembalikan apa adanya."""
    return value.current() if isinstance(value, Translated) else value


def normalize(code) -> str:
    return code if isinstance(code, str) and code in LANGUAGES else DEFAULT_LANGUAGE


def set_language(code) -> str:
    global _language
    _language = normalize(code)
    return _language


def get_language() -> str:
    return _language


def _lookup(key: str, values: dict) -> str:
    entry = STRINGS.get(key)
    if entry is None:  # jangan sampai aplikasi berhenti karena satu teks
        logging.warning("Kunci terjemahan tidak ada: %s", key)
        return key
    column = list(LANGUAGES).index(_language)
    template = entry[column] if column < len(entry) and entry[column] else entry[0]
    if not values:
        return template
    try:
        return template.format(**{name: current(v) for name, v in values.items()})
    except (KeyError, IndexError, ValueError):
        logging.warning("Format terjemahan salah: %s", key, exc_info=True)
        return template


def t(key: str, /, **values) -> Translated:
    return Translated(lambda: _lookup(key, values))


def join(separator: str, parts: list) -> Translated:
    parts = list(parts)
    return Translated(lambda: separator.join(str(current(p)) for p in parts))


def first_line(text: str) -> Translated:
    return Translated(lambda: str(current(text)).split("\n", 1)[0])


def retranslate(widget) -> None:
    """Terapkan bahasa aktif ke widget beserta seluruh isinya."""
    for option in ("text", "placeholder_text"):
        try:
            value = widget.cget(option)
        except Exception:  # widget ini tidak punya opsi tersebut
            continue
        if isinstance(value, Translated):
            widget.configure(**{option: value.current()})
    for child in widget.winfo_children():
        retranslate(child)
