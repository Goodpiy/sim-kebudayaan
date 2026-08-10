"""
database.py
============
Lapisan koneksi database SQLite.
- WAL mode + timeout 10s -> mencegah "database is locked".
- Semua query WAJIB pakai parameterized query (?) -> mencegah SQL Injection.
"""

import sqlite3
from config import Config


def get_db_connection():
    """Buka koneksi baru ke SQLite dengan pengaturan anti-locked."""
    conn = sqlite3.connect(Config.DATABASE_PATH, timeout=Config.DB_TIMEOUT)
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA journal_mode={Config.DB_JOURNAL_MODE};")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Membuat seluruh tabel jika belum ada. Dipanggil sekali saat app start."""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'operator', -- 'admin' | 'operator'
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_situs TEXT NOT NULL,
            kategori TEXT NOT NULL,          -- Candi, Museum, Situs, Bangunan Cagar Budaya, dst
            provinsi TEXT NOT NULL,
            kabupaten TEXT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            status_risiko TEXT DEFAULT 'Aman', -- Aman, Waspada, Bahaya
            deskripsi TEXT,
            foto_path TEXT,
            dibuat_oleh INTEGER,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (dibuat_oleh) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS simulasi_bencana (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id INTEGER NOT NULL,
            jenis_bencana TEXT NOT NULL,     -- Gempa, Banjir, Longsor, Kebakaran, Tsunami
            radius_km REAL NOT NULL,
            indeks_kerentanan REAL,          -- 0.0 - 1.0
            catatan TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            aksi TEXT NOT NULL,              -- CREATE, UPDATE, DELETE, LOGIN, BACKUP, dst
            entitas TEXT NOT NULL,           -- nama tabel/objek yang diubah
            entitas_id INTEGER,
            detail TEXT,
            ip_address TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_assets_status ON assets(status_risiko);
        CREATE INDEX IF NOT EXISTS idx_assets_provinsi ON assets(provinsi);
        """
    )
    conn.commit()
    conn.close()
