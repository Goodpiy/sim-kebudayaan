"""
config.py
=========
Konfigurasi terpusat untuk SIM-BUDAYA.
Dipisah dari app.py agar mudah diubah tanpa menyentuh logika utama
(prinsip Separation of Concerns untuk arsitektur enterprise).
"""

import os

# ── Base Path ────────────────────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Konfigurasi dasar yang dipakai di semua environment."""

    BASE_DIR = BASE_DIR

    # Security
    SECRET_KEY = os.environ.get("SIMBUDAYA_SECRET_KEY", "ganti-di-production-jangan-hardcode")

    # Database (SQLite - ringan, cocok untuk laptop low-spec)
    DATABASE_PATH = os.path.join(BASE_DIR, "database.db")
    DB_TIMEOUT = 10  # detik, mencegah "database is locked"
    DB_JOURNAL_MODE = "WAL"  # Write-Ahead Logging: baca & tulis bisa bersamaan

    # Upload & Storage
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB, biar RAM/CPU laptop tetap adem

    # PDF / Dokumen SOP
    PDF_OUTPUT_FOLDER = os.path.join(BASE_DIR, "static", "generated_pdf")

    # Sesi & Keamanan
    PERMANENT_SESSION_LIFETIME = 1800  # 30 menit auto logout (session timeout SPBE)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Simulator Bencana
    RADIUS_MIN_KM = 1
    RADIUS_MAX_KM = 10

    # Identitas Instansi (dipakai di base.html)
    INSTANSI_NAME = "Pusat Data dan Informasi Kebudayaan"
    APP_NAME = "SIM-BUDAYA"
    APP_FULLNAME = "Sistem Simulator & Modeler Proteksi Bencana Cagar Budaya Nusantara"

    # Akun default yang dibuat otomatis saat pertama kali dijalankan (Modul 8)
    # SEGERA GANTI PASSWORD INI setelah login pertama kali.
    DEFAULT_ADMIN_USERNAME = "admin"
    DEFAULT_ADMIN_PASSWORD = "admin123"
    DEFAULT_OPERATOR_USERNAME = "operator"
    DEFAULT_OPERATOR_PASSWORD = "operator123"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def ensure_runtime_folders():
    """Auto-create folder penting supaya app tidak crash saat pertama kali dijalankan."""
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(Config.PDF_OUTPUT_FOLDER, exist_ok=True)
