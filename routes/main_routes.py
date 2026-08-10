"""
routes/main_routes.py
=======================
Blueprint untuk halaman umum: Dashboard (index), Statistik, Pengaturan.
"""

import os
import shutil
from datetime import datetime

from flask import Blueprint, render_template, jsonify, request, flash, redirect, url_for

from config import Config
from database import get_db_connection
from modules.analytics_engine import (
    get_stat_cards,
    get_sebaran_kerentanan_per_provinsi,
    get_distribusi_kategori,
    get_tren_simulasi_bulanan,
)
from modules.audit_logger import ambil_log_terbaru, catat_log
from modules.auth import (
    login_required, role_required, current_user,
    buat_user, username_sudah_dipakai, ambil_semua_user, hapus_user, ganti_role_user,
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def index():
    """Modul 10: Dashboard utama dengan Stat Cards."""
    try:
        stats = get_stat_cards()
        conn = get_db_connection()
        aset_bahaya_terbaru = conn.execute(
            """
            SELECT id, nama_situs, provinsi, status_risiko
            FROM assets
            WHERE status_risiko IN ('Bahaya', 'Waspada')
            ORDER BY updated_at DESC
            LIMIT 6
            """
        ).fetchall()
        conn.close()
        return render_template(
            "index.html", stats=stats, aset_terbaru=aset_bahaya_terbaru
        )
    except Exception as e:
        return render_template("index.html", stats={}, aset_terbaru=[], error=str(e)), 200


@main_bp.route("/statistik")
@login_required
def statistik():
    """Modul 6: Halaman Visual Analytics."""
    try:
        data = {
            "sebaran_provinsi": get_sebaran_kerentanan_per_provinsi(),
            "distribusi_kategori": get_distribusi_kategori(),
            "tren_simulasi": get_tren_simulasi_bulanan(),
        }
        return render_template("statistik.html", data=data)
    except Exception as e:
        return render_template("statistik.html", data=None, error=str(e)), 200


BACKUP_FOLDER = os.path.join(Config.BASE_DIR if hasattr(Config, "BASE_DIR") else ".", "database", "backups")


@main_bp.route("/pengaturan")
@role_required("admin")
def pengaturan():
    """Modul 9: Halaman System Maintenance & Audit Log (khusus admin)."""
    try:
        logs = ambil_log_terbaru(50)
        info = _system_info()
        return render_template("pengaturan.html", logs=logs, info=info)
    except Exception as e:
        return render_template("pengaturan.html", logs=[], info={}, error=str(e)), 200


def _system_info():
    """Modul 9: Ringkasan info sistem untuk kartu System Info."""
    conn = get_db_connection()
    total_aset = conn.execute("SELECT COUNT(*) c FROM assets").fetchone()["c"]
    total_user = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
    total_log = conn.execute("SELECT COUNT(*) c FROM audit_log").fetchone()["c"]
    conn.close()

    db_size_kb = 0
    if os.path.exists(Config.DATABASE_PATH):
        db_size_kb = round(os.path.getsize(Config.DATABASE_PATH) / 1024, 1)

    jumlah_pdf_temp = 0
    if os.path.exists(Config.PDF_OUTPUT_FOLDER):
        jumlah_pdf_temp = len(
            [f for f in os.listdir(Config.PDF_OUTPUT_FOLDER) if f.endswith(".pdf")]
        )

    jumlah_backup = 0
    if os.path.exists(BACKUP_FOLDER):
        jumlah_backup = len([f for f in os.listdir(BACKUP_FOLDER) if f.endswith(".db")])

    return {
        "total_aset": total_aset,
        "total_user": total_user,
        "total_log": total_log,
        "db_size_kb": db_size_kb,
        "jumlah_pdf_temp": jumlah_pdf_temp,
        "jumlah_backup": jumlah_backup,
        "journal_mode": Config.DB_JOURNAL_MODE,
        "db_timeout": Config.DB_TIMEOUT,
    }


@main_bp.route("/pengaturan/backup", methods=["POST"])
@role_required("admin")
def backup_database():
    """Modul 9: Backup SQLite .db 1-Klik, disimpan di database/backups/."""
    try:
        os.makedirs(BACKUP_FOLDER, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_simbudaya_{timestamp}.db"
        backup_path = os.path.join(BACKUP_FOLDER, backup_name)
        shutil.copyfile(Config.DATABASE_PATH, backup_path)
        catat_log(None, "BACKUP", "database", None, f"Backup dibuat: {backup_name}")
        return jsonify({"success": True, "file": backup_name}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/pengaturan/restore", methods=["POST"])
@role_required("admin")
def restore_database():
    """Modul 9: Restore database dari file backup .db yang diupload."""
    try:
        file = request.files.get("backup_file")
        if not file or not file.filename.endswith(".db"):
            return jsonify({"success": False, "error": "File backup tidak valid (harus .db)."}), 400

        # Backup dulu keadaan sekarang sebelum ditimpa, untuk jaga-jaga
        os.makedirs(BACKUP_FOLDER, exist_ok=True)
        pre_restore_name = f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        shutil.copyfile(Config.DATABASE_PATH, os.path.join(BACKUP_FOLDER, pre_restore_name))

        file.save(Config.DATABASE_PATH)
        catat_log(None, "RESTORE", "database", None, f"Restore dari file: {file.filename}")
        return jsonify({"success": True}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/pengaturan/clear-temp", methods=["POST"])
@role_required("admin")
def clear_temp_files():
    """Modul 9: Bersihkan file PDF sementara di static/generated_pdf/."""
    try:
        dihapus = 0
        if os.path.exists(Config.PDF_OUTPUT_FOLDER):
            for f in os.listdir(Config.PDF_OUTPUT_FOLDER):
                if f.endswith(".pdf"):
                    os.remove(os.path.join(Config.PDF_OUTPUT_FOLDER, f))
                    dihapus += 1
        catat_log(None, "CLEAR_TEMP", "system", None, f"{dihapus} file PDF sementara dihapus")
        return jsonify({"success": True, "dihapus": dihapus}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/pengaturan/users")
@role_required("admin")
def kelola_user():
    """Modul 8: Halaman Manajemen Pengguna (khusus admin) - lihat & tambah akun."""
    try:
        daftar_user = ambil_semua_user()
        return render_template("kelola_user.html", daftar_user=daftar_user)
    except Exception as e:
        return render_template("kelola_user.html", daftar_user=[], error=str(e)), 200


@main_bp.route("/pengaturan/users/tambah", methods=["POST"])
@role_required("admin")
def tambah_user():
    """Modul 8: Membuat akun baru (admin atau operator) dari UI."""
    try:
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "operator")

        if role not in ("admin", "operator"):
            role = "operator"

        if not username or not password:
            flash("Username dan password wajib diisi.", "error")
            return redirect(url_for("main.kelola_user"))

        if len(password) < 6:
            flash("Password minimal 6 karakter.", "error")
            return redirect(url_for("main.kelola_user"))

        if username_sudah_dipakai(username):
            flash(f"Username '{username}' sudah dipakai, pilih username lain.", "error")
            return redirect(url_for("main.kelola_user"))

        buat_user(username, password, role=role)
        catat_log(current_user()["id"], "CREATE", "users", None, f"Membuat akun baru: {username} ({role})")
        flash(f"Akun '{username}' berhasil dibuat sebagai {role}.", "success")
        return redirect(url_for("main.kelola_user"))

    except Exception as e:
        flash(f"Gagal membuat akun: {e}", "error")
        return redirect(url_for("main.kelola_user"))


@main_bp.route("/pengaturan/users/<int:user_id>/hapus", methods=["POST"])
@role_required("admin")
def hapus_user_route(user_id):
    """Modul 8: Menghapus akun (tidak bisa menghapus akun sendiri yang sedang login)."""
    try:
        if user_id == current_user()["id"]:
            return jsonify({"success": False, "error": "Tidak bisa menghapus akun sendiri yang sedang login."}), 400

        hapus_user(user_id)
        catat_log(current_user()["id"], "DELETE", "users", user_id, "Menghapus akun pengguna")
        return jsonify({"success": True}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500