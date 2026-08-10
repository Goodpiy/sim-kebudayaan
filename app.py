"""
app.py
=======
Entry point utama SIM-BUDAYA.
Menggunakan Application Factory Pattern agar modular & mudah di-test.

Cara menjalankan:
    pip install -r requirements.txt
    python app.py
Lalu buka: http://127.0.0.1:5000
"""

from datetime import timedelta
from flask import Flask, render_template

from config import CONFIG_MAP, ensure_runtime_folders, Config
from database import init_db
from modules.auth import ensure_default_users, current_user

from routes.main_routes import main_bp
from routes.simulator_routes import simulator_bp
from routes.asset_routes import asset_bp
from routes.api_routes import api_bp
from routes.auth_routes import auth_bp


def create_app(env="development"):
    app = Flask(__name__)
    app.config.from_object(CONFIG_MAP.get(env, CONFIG_MAP["development"]))
    # Modul 8: session timeout otomatis (nilai dalam detik dari config -> timedelta)
    app.permanent_session_lifetime = timedelta(seconds=Config.PERMANENT_SESSION_LIFETIME)

    # Pastikan folder upload & pdf ada sebelum request pertama
    ensure_runtime_folders()

    # Inisialisasi database (create table jika belum ada)
    init_db()

    # Modul 8: buat akun admin & operator default jika belum ada user sama sekali
    ensure_default_users()

    # Registrasi seluruh Blueprint (modular routing)
    app.register_blueprint(main_bp)
    app.register_blueprint(simulator_bp)
    app.register_blueprint(asset_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)

    # Context processor: variabel identitas Pusdatin & user login tersedia di semua template
    @app.context_processor
    def inject_branding():
        return {
            "APP_NAME": Config.APP_NAME,
            "APP_FULLNAME": Config.APP_FULLNAME,
            "INSTANSI_NAME": Config.INSTANSI_NAME,
            "logged_in_user": current_user(),
        }

    # Error handler global -> server tidak pernah menampilkan traceback mentah
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html") if _has_404_template() else (
            "<h1>404 - Halaman tidak ditemukan</h1>", 404
        )

    @app.errorhandler(413)
    def file_too_large(e):
        return {"success": False, "error": "Ukuran file melebihi batas 2MB."}, 413

    @app.errorhandler(500)
    def internal_error(e):
        return {"success": False, "error": "Terjadi kesalahan internal pada server."}, 500

    return app


def _has_404_template():
    import os
    return os.path.exists(os.path.join("templates", "errors", "404.html"))


# === TAMBAHAN UNTUK VERCEL ===
# Ekspor instance app di tingkat paling luar (top-level) agar dibaca Vercel
app = create_app("production")


if __name__ == "__main__":
    # Untuk pengujian lokal
    app.run(host="127.0.0.1", port=5000, debug=True)
