<<<<<<< HEAD
# SIM-BUDAYA
**Sistem Simulator & Modeler Proteksi Bencana Cagar Budaya Nusantara**
Pusat Data dan Informasi Kebudayaan (Pusdatin) — Kemenbud, standar SPBE.

## Struktur Folder

```
sim-budaya-enterprise/
├── app.py                     # Entry point (Application Factory)
├── config.py                  # Konfigurasi terpusat
├── database.py                # Koneksi & init SQLite (WAL mode)
├── requirements.txt
├── modules/
│   ├── simulator_engine.py    # Algoritma radius bencana (Haversine + indeks kerentanan)
│   ├── pdf_generator.py       # Generator dokumen SOP evakuasi (ReportLab)
│   ├── analytics_engine.py    # Query agregasi untuk chart
│   └── audit_logger.py        # Audit trail SPBE
├── routes/
│   ├── main_routes.py         # Dashboard, statistik, pengaturan, backup
│   ├── simulator_routes.py    # Halaman & API simulator GIS
│   ├── asset_routes.py        # CRUD aset + export PDF
│   └── api_routes.py          # Endpoint JSON untuk Chart.js
├── templates/
│   ├── base.html              # Layout induk (navbar, sidebar, desain Pusdatin)
│   ├── index.html
│   ├── simulator.html
│   ├── katalog.html
│   ├── detail.html
│   ├── tambah.html
│   ├── statistik.html
│   └── pengaturan.html
└── static/
    ├── uploads/                # Foto aset (auto-dibuat)
    └── generated_pdf/          # Output PDF SOP (auto-dibuat)
```

## Cara Menjalankan

```bash
# 1. Buat virtual environment (opsional tapi disarankan)
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependensi
pip install -r requirements.txt

# 3. Jalankan aplikasi
python app.py
```

Buka browser ke: **http://127.0.0.1:5000**

Database `database.db` akan otomatis dibuat beserta seluruh tabel saat
`app.py` pertama kali dijalankan (lihat `database.py -> init_db()`).

## Menambahkan Data Contoh (opsional)

Karena database masih kosong saat pertama dijalankan, gunakan menu
**Tambah Aset** di sidebar untuk mulai memasukkan data situs cagar budaya
(klik peta untuk mengambil koordinat otomatis).

## Catatan Teknis

- **Anti "database locked"**: setiap koneksi memakai `timeout=10` detik dan
  `PRAGMA journal_mode=WAL`.
- **Anti SQL Injection**: seluruh query memakai parameterized query (`?`).
- **Upload aman**: dibatasi `MAX_CONTENT_LENGTH = 2MB`, ekstensi divalidasi,
  nama file di-sanitize dengan `secure_filename()`.
- **Tahan error**: setiap endpoint dibungkus `try/except` dan mengembalikan
  respons JSON/HTML yang rapi, bukan traceback mentah.
- **Ringan di laptop low-spec**: tanpa Node.js/bundler — Tailwind, Leaflet,
  Alpine.js, dan Chart.js semua dimuat lewat CDN.
=======
# sim-kebudayaan
SIM-BUDAYA: sistem digital untuk melindungi cagar budaya Nusantara dari bencana. Memetakan aset budaya, mensimulasikan dampak bencana secara spasial, dan menghasilkan SOP evakuasi otomatis — membantu Pusdatin Kebudayaan &amp; BPBD mengambil keputusan mitigasi lebih cepat dan berbasis data, demi menjaga warisan budaya bangsa tetap lestari.
>>>>>>> c04839c5b26a5ca24f0dd79181fc612d0207b041
