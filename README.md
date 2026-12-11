<p align="center">
  <img src="assets/banners/xeonlive-banner-1280x420.png" alt="XeonLive Banner" width="100%">
</p>

<p align="center">
  <img src="icon/icon.png" alt="XeonLive Icon" width="76">
</p>

<h1 align="center">XeonLive</h1>

<p align="center">
  <strong>Local LAN File Sharing &amp; Private Upload Server</strong><br>
  Berbasis Python (Flask + PySide6) dengan arsitektur MVC &amp; OOP, QR Code akses cepat, dan audit log <code>log.json</code>.
</p>

---

## Fitur Utama

### 1. Web File Share (Responsif untuk HP, Tablet, dan Desktop)
- **Telusuri Folder Share**: Navigasi subfolder dengan breadcrumb, pencarian nama file, pengurutan (Nama, Terbaru, Ukuran, Jenis), serta mode tampilan **Daftar** dan **Grid** (dengan thumbnail foto).
- **Pratinjau & Streaming Media**: Putar video (mendukung *HTTP Range Requests* `206 Partial Content` untuk seeking lancar), audio, gambar, PDF, dan file teks langsung dari browser.
- **Tampilan Blue Light**: Bersih, kontras tinggi, tanpa bergantung pada CDN eksternal sehingga tetap cepat di jaringan lokal tanpa internet. Pada layar HP, navigasi utama berpindah ke bilah bawah (*bottom bar*).

### 2. Upload Privat dari Perangkat Lain
- **Folder Upload Bersifat Privat (*Write-Only*)**: Isi folder upload tidak ditampilkan di web dan semua percobaan baca/pratinjau/unduh ke folder upload ditolak server (`403 Forbidden`).
- **Validasi Nama File Duplikat (`409 Conflict`)**: Jika file dengan nama sama sudah ada di folder tujuan, server menolak agar tidak menimpa file lama, sekaligus menyediakan dua opsi di UI:
  1. **Ganti nama manual** langsung sebelum/saat mengunggah.
  2. **Ganti nama otomatis** (`nama (1).ext`, dst.).
- **Multi-File & Drag-and-Drop**: Dilengkapi progress bar unggahan nyata dan sanitasi nama file yang aman untuk Windows.

### 3. Desktop GUI (PySide6)
- **Auto-Start Server + Alert Loading**: Saat `python run.py` dijalankan, server langsung dinyalakan otomatis di background thread dengan banner loading *"Sedang membuka server..."*.
- **QR Code Alamat LAN**: Menampilkan QR Code tajam berisi `http://<IP>:<port>` agar HP tinggal memindai tanpa mengetik alamat. Mendukung pemilihan IP LAN dan memberi peringatan jika adapter virtual (seperti VirtualBox `192.168.56.1`) terpilih.
- **Konfigurasi Langsung dari GUI**: Ubah folder share, folder upload, port, batas ukuran upload, dan opsi file tersembunyi langsung ke `config.json`.
- **Jendela Riwayat Aktivitas (`log.json`)**: Modul jendela khusus di dalam aplikasi untuk melihat, mencari, memfilter (Upload, Download, Pratinjau, Akses, Diblokir, Konflik), serta membersihkan catatan aktivitas di `log.json`.

### 4. Keamanan & Audit Log
- **Proteksi Path Traversal**: Setiap path divalidasi dengan `Path.is_relative_to()` agar tidak bisa keluar dari folder root.
- **Audit Log `log.json`**: Mencatat IP klien, jenis aktivitas (`access`, `browse`, `preview`, `download`, `upload`, `upload_conflict`, `blocked`), nama file, waktu, dan status HTTP secara *thread-safe* dengan *atomic write*.

---

## Struktur Proyek (MVC + OOP)

```text
LiveServerKonten/
├── assets/
│   └── banners/
│       └── xeonlive-banner-1280x420.png # Banner header untuk README
├── icon/
│   └── icon.png                         # Logo aplikasi XeonLive (master)
├── config.json                         # Konfigurasi server & path folder
├── log.json                            # Catatan aktivitas server (otomatis dibuat)
├── requirements.txt                    # Dependensi Python
├── run.py                              # Entry point utama (GUI default, --cli opsional)
├── LOGO_PROMPT.md                      # Kumpulan prompt untuk membuat logo PNG XeonLive
├── README.md                           # Dokumentasi proyek
├── xeonlive/
│   ├── __init__.py                     # XeonLiveApp & create_app()
│   ├── config.py                       # AppConfig (load, validate, save config.json)
│   ├── models/
│   │   ├── activity_logger.py          # ActivityLogger (thread-safe JSON audit log)
│   │   ├── file_entry.py               # FileEntry value object & deteksi media
│   │   ├── network_info.py             # NetworkInfoProvider (deteksi IP LAN & virtual)
│   │   └── storage_repository.py       # FileStorageRepository (browse, upload, safety)
│   ├── controllers/
│   │   ├── web_controller.py           # Render halaman HTML utama
│   │   └── api_controller.py           # Endpoint REST/JSON, upload, stream, download
│   ├── desktop/
│   │   ├── main_window.py              # Jendela utama PySide6
│   │   ├── log_viewer.py               # Jendela tabel riwayat log.json
│   │   ├── qr_generator.py             # Renderer QR Code ke QPixmap
│   │   └── server_runner.py            # WSGI threaded server runner (start/stop bersih)
│   ├── views/
│   │   └── index.html                  # Template antarmuka web (Jinja2)
│   └── static/
│       ├── img/icon.png                # Ikon transparan untuk web & GUI
│       ├── css/app.css                 # Stylesheet responsif Blue Light
│       └── js/app.js                   # Logika frontend (browse, preview, upload)
└── tests/
    ├── test_xeonlive.py                # Pengujian API, keamanan, upload, dan log.json
    └── test_desktop_gui.py             # Pengujian GUI PySide6, QR, dan autostart
```

---

## Persyaratan & Instalasi

- Python 3.10 atau lebih baru (diuji pada Python 3.12).
- Pasang dependensi:

```powershell
pip install -r requirements.txt
```

---

## Konfigurasi (`config.json`)

File `config.json` dapat diedit manual maupun langsung melalui GUI:

```json
{
  "app_name": "XeonLive",
  "host": "0.0.0.0",
  "port": 8080,
  "share_path": "E:\\kontenn\\video endorse",
  "upload_path": "E:\\kontenn\\mentahan bahann",
  "auto_create_dirs": true,
  "show_hidden_files": false,
  "max_upload_mb": 4096,
  "log_file": "log.json",
  "max_log_entries": 1000
}
```

| Field | Keterangan |
|---|---|
| `app_name` | Nama aplikasi yang tampil di web dan GUI |
| `host` | Alamat bind server (`0.0.0.0` agar dapat diakses dari perangkat lain di LAN) |
| `port` | Port HTTP server (default `8080`) |
| `share_path` | Folder default yang dibagikan dan dapat dijelajahi/diunduh |
| `upload_path` | Folder default privat untuk menerima unggahan dari perangkat lain |
| `auto_create_dirs` | Buat folder otomatis jika belum ada (`true`/`false`) |
| `show_hidden_files` | Tampilkan file berawalan titik di folder share (`true`/`false`) |
| `max_upload_mb` | Batas maksimum ukuran pengiriman upload (MB) |
| `log_file` | Nama atau path file JSON untuk menyimpan riwayat aktivitas |
| `max_log_entries` | Jumlah maksimum entri log yang disimpan di `log.json` |

---

## Cara Menjalankan

### 1. Mode Desktop GUI (Default, Server Otomatis Menyala)
```powershell
python run.py
```

Jika ingin membuka GUI tanpa langsung menyalakan server:
```powershell
python run.py --no-autostart
```

### 2. Mode Terminal / CLI (Tanpa GUI)
```powershell
python run.py --cli
```

Untuk mengganti port sementara di mode CLI:
```powershell
python run.py --cli --port 8090
```

### 3. Akses dari HP atau Perangkat Lain
1. Pastikan PC dan HP terhubung ke jaringan Wi-Fi yang sama.
2. Pindai **QR Code** yang tampil di jendela XeonLive, atau ketik alamat `http://<IP-LAN>:<port>` di browser HP.
3. Jika HP tidak dapat terhubung, pastikan **Windows Defender Firewall** mengizinkan Python pada jaringan *Private* untuk port yang digunakan (default `8080`).

---

## Build Executable Windows (`.exe`)

Untuk membundle XeonLive menjadi aplikasi Windows portabel (`--onedir`) menggunakan PyInstaller:

```powershell
.\build.bat
```

Hasil build berada di `dist\XeonLive\XeonLive.exe`. Seluruh aset (template HTML, CSS, JS, ikon, serta runtime Python + PySide6 + Flask) sudah dibundle di dalam folder `dist\XeonLive\`. Saat pertama kali dijalankan di PC Windows lain, `config.json`, `log.json`, serta folder default `share` dan `uploads` akan dibuat otomatis di sebelah `XeonLive.exe`.

---

## Pengujian

Jalankan seluruh rangkaian unit & integration test:

```powershell
python -m unittest discover -s tests -v
```
