# Flaxen Launcher

[English](README.md)

Aplikasi desktop Windows untuk menemukan folder project (misalnya addon Minecraft Bedrock), membukanya di Visual Studio Code, dan menjalankan perintah lewat terminal bawaan.

Tampilan aplikasi tersedia dalam bahasa **Inggris** (bawaan) dan **Indonesia**.

## Bahasa

Aplikasi pertama kali tampil dalam bahasa Inggris. Untuk menggantinya, buka **Settings > General > Language** lalu pilih **Bahasa Indonesia**. Perubahan langsung berlaku dan tetap tersimpan setelah aplikasi dibuka ulang. Tombol Yes/No dan jendela pilih file mengikuti bahasa Windows.

Panduan di bawah memakai label bahasa Indonesia.

## Fitur

- Tampilan bahasa Inggris dan Indonesia
- Panduan awal saat pertama kali dibuka
- Pemindaian folder dengan kedalaman yang bisa diatur, pencarian, Favorit, dan Recent Projects
- Detail project: jumlah file, jumlah folder, status akses, dan waktu terakhir diubah
- Membuka project di Visual Studio Code
- Membuat folder project, dan menghapusnya secara **permanen**
- Terminal CMD/PowerShell di dalam aplikasi
- Deteksi dan pengaturan Node.js (otomatis, pilih `node.exe`, atau folder portable)

## Kebutuhan

- Windows 10 (1809 ke atas) atau Windows 11
- Python 3.10 ke atas (untuk menjalankan dari source)
- Visual Studio Code, dipasang dengan opsi **Add to PATH**
- Node.js, hanya untuk perintah `node`/`npm` ([unduh](https://nodejs.org/en/download))

## Instalasi

```
git clone https://github.com/flaxencraft/Flaxen-Launcher.git
cd FLaxen-Launcher-main
py -m pip install -r requirements.txt
```

## Menjalankan dari source

```
py main.pyw
```

Bisa juga dengan double-click `main.pyw`.

## Cara memakai

1. Saat pertama dibuka, ikuti panduan awal atau klik **Lewati panduan**. Panduan bisa diulang dari **Pengaturan > Umum**.
2. Klik **Tambah Lokasi Scan** lalu pilih folder induk. Setiap subfolder dianggap sebagai project.
3. Klik project untuk melihat detailnya. Double-click, atau pakai **Buka di VS Code**, untuk membukanya.
4. Gunakan **☆ Favorit** untuk menandai favorit. **Hapus dari daftar** mengeluarkan project dari daftar tanpa menghapus foldernya.
5. **Terminal** (kanan atas) membuka shell di folder project yang dipilih.
6. Ubah kedalaman scan di **Pengaturan > Project**, lalu klik **Pindai ulang**.

Anda juga bisa membuka satu folder lewat **Pilih Folder Project**, atau membuat folder baru lewat **Buat Folder Project**.

> **Peringatan:** **Hapus Folder Project** menghapus folder beserta seluruh isinya secara permanen, tidak masuk Recycle Bin. Periksa lokasinya baik-baik sebelum menyetujui.

Jumlah file dan folder serta waktu terakhir diubah hanya melihat direktori utama project. Daftar menampilkan maksimal 60 item; gunakan pencarian untuk sisanya.

## Pengaturan Node.js

Buka **Pengaturan > Node.js**:

| Pilihan | Keterangan |
|---|---|
| Otomatis | Mencari di PATH, lalu lokasi instalasi standar Windows |
| Pilih node.exe | Memakai file tertentu |
| Folder portable | Memakai folder Node.js versi ZIP |

Klik **Periksa** untuk melihat versi, lokasi, dan status npm. Jika pilihan manual rusak atau hilang, aplikasi memberi tahu lalu sementara memakai hasil deteksi otomatis. Folder cache dan paket global npm boleh dikosongkan.

## Lokasi data

`%APPDATA%\ProjectLauncher\` berisi `config.json`, `recent.json`, dan `logs\app.log`. Nama folder `ProjectLauncher` dipertahankan agar pengaturan yang sudah ada tetap terbaca. Data versi lama di `%USERPROFILE%\.project_launcher\` dibaca otomatis dan tidak diubah.

Untuk memakai folder lain, atur environment variable `PROJECT_LAUNCHER_HOME` (data versi lama tidak dibaca).

## Troubleshooting

| Masalah | Solusi |
|---|---|
| Node.js tidak ditemukan | Pasang Node.js lalu klik **Periksa**, atau pilih lokasinya |
| VS Code tidak terbuka | Pasang ulang dengan **Add to PATH**, lalu buka ulang aplikasi |
| VS Code memakai Node.js yang berbeda | Tutup semua jendela VS Code, lalu buka lagi dari launcher |
| `npm` diblokir di PowerShell | Gunakan `npm.cmd` atau shell CMD |
| File pengaturan rusak | Salinannya disimpan sebagai `config.bak`; aplikasi memakai pengaturan awal |
| Error lain | Klik **Detail teknis** atau lihat `logs\app.log` |

## Build executable

```
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller FlaxenLauncher.spec
```

Hasil: `dist\FlaxenLauncher.exe`

Workflow GitHub Actions membangun file yang sama. Jalankan manual dari tab **Actions** untuk mendapatkannya sebagai artifact, atau push tag `v*` (misalnya `v1.0.0`) agar file itu juga dilampirkan ke GitHub Release.

## Struktur project

```
main.pyw                titik masuk
launcher/app.py         alur aplikasi
launcher/ui.py          tampilan dasar
launcher/sidebar.py     daftar project
launcher/settings.py    jendela Pengaturan
launcher/onboarding.py  panduan awal
launcher/dialogs.py     dialog error dan panel Node.js
launcher/config.py      lokasi data, default, dan validasi
launcher/i18n.py        teks bahasa Inggris dan Indonesia
launcher/node.py        deteksi Node.js
tests/                  unit test (tanpa GUI)
```

## Kontribusi

Buat issue atau pull request. Sebelum mengirim, jalankan:

```
py -m unittest discover -s tests -v
```

Jangan commit path pribadi, log, atau file konfigurasi.

## Kredit

- **Flaxen Zikari**: Pencipta dan Pengembang Project
- **ChatGPT (GPT-6)**: Asisten AI, bantuan desain dan pengembangan
- **Claude (Sonnet 5.6)**: Asisten AI, bantuan coding dan pengembangan

## Lisensi

Dirilis di bawah [Lisensi MIT](LICENSE). Copyright (c) 2026 Flaxen Zikari.
