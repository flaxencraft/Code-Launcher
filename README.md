# Project Launcher

Aplikasi desktop Windows untuk menemukan folder project (misalnya addon Minecraft Bedrock),
membukanya di Visual Studio Code, dan menjalankan perintah lewat terminal bawaan.

## Fitur
- Panduan awal untuk pengguna baru
- Pemindaian folder, pencarian, Favorit, dan Recent Projects
- Buat dan hapus folder project (hapus bersifat **permanen**)
- Terminal CMD/PowerShell di dalam aplikasi
- Deteksi dan pengaturan Node.js (otomatis, pilih file, atau portable)

## Kebutuhan
- Windows 10 (1809+) atau Windows 11
- Python 3.10+ (hanya jika menjalankan dari source)
- Visual Studio Code, pasang dengan opsi **Add to PATH**
- Node.js, untuk perintah `node`/`npm` ([unduh](https://nodejs.org/en/download))

## Menjalankan dari source
```
git clone https://github.com/flaxencraft/Flaxen-Launcher.git
cd Flaxen-Launcher
py -m pip install -r requirements.txt
py main.pyw
```
Atau double-click `main.pyw`.

## Panduan awal
Muncul saat pertama kali dibuka: perkenalan, Node.js, folder project, lalu ringkasan.
Bisa dilewati, dan bisa diulang dari **Pengaturan > Umum**.

## Mengatur Node.js
Buka **Pengaturan > Node.js**:

| Pilihan | Keterangan |
|---|---|
| Otomatis | Mencari di PATH, lalu lokasi instalasi standar Windows |
| Pilih node.exe | Memakai file tertentu |
| Folder portable | Folder Node.js versi ZIP |

Klik **Periksa** untuk melihat versi, lokasi, dan status npm. Jika pilihan manual rusak atau
hilang, aplikasi memberi tahu lalu sementara memakai hasil deteksi otomatis.
Folder cache/paket global npm boleh dikosongkan.

## Cara memakai
1. **Add Scan Location**, pilih folder induk. Setiap subfolder dianggap project.
2. Klik project untuk melihat detail, double-click untuk membuka di VS Code.
3. **Terminal** di kanan atas membuka shell di folder project yang dipilih.
4. Kedalaman scan diatur di **Pengaturan > Project**.

Jumlah file/folder dan "Terakhir Diubah" hanya melihat direktori utama.
Daftar menampilkan maksimal 60 item; sisanya lewat pencarian.

## Lokasi data
`%APPDATA%\ProjectLauncher\` berisi `config.json`, `recent.json`, dan `logs\app.log`.
Data versi lama di `%USERPROFILE%\.project_launcher\` dibaca otomatis (tidak diubah).
Untuk memakai folder lain, set environment variable `PROJECT_LAUNCHER_HOME`
(data versi lama tidak dibaca). Berguna juga untuk mencoba tampilan pengguna baru.

## Troubleshooting
| Masalah | Solusi |
|---|---|
| Node.js tidak ditemukan | Pasang Node.js lalu klik **Periksa**, atau pilih lokasinya |
| VS Code tidak terbuka | Pasang ulang dengan **Add to PATH**, lalu buka ulang aplikasi |
| Node di VS Code bukan yang dipilih | Tutup semua jendela VS Code, lalu buka lagi dari launcher |
| `npm` diblokir di PowerShell | Gunakan `npm.cmd` atau shell CMD |
| Pengaturan rusak | Salinannya ada di `config.bak`; aplikasi memakai pengaturan awal |
| Error lain | Klik **Detail teknis** atau lihat `logs\app.log` |

## Build executable
```
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller ProjectLauncher.spec
```
Hasil: `dist\ProjectLauncher.exe`

## Struktur
```
main.pyw              titik masuk
launcher/app.py       alur aplikasi
launcher/ui.py        tampilan dasar
launcher/sidebar.py   daftar project
launcher/settings.py  jendela Pengaturan
launcher/onboarding.py panduan awal
launcher/dialogs.py   dialog error dan panel Node.js
launcher/config.py    lokasi data, default, dan validasi pengaturan
launcher/node.py      deteksi dan validasi Node.js
tests/                unit test (tanpa GUI)
```

## Kontribusi
Buat issue atau pull request. Sebelum mengirim, jalankan:
```
py -m unittest discover -s tests -v
```
Jangan commit path pribadi, log, atau file konfigurasi.

## Acknowledgements

Project Launcher is created and maintained by Flaxen.

AI tools, including Claude (Anthropic) and ChatGPT (OpenAI), were used to assist with code generation, debugging, and development.

The project is reviewed, integrated, and maintained by the author.
