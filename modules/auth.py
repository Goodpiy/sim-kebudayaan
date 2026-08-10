"""
modules/auth.py
=================
Modul 8: User & System Security.
- Password hashing (Werkzeug, bukan plaintext)
- Login/logout berbasis session Flask
- Decorator login_required & role_required untuk membatasi akses
- Session timeout otomatis (dibaca dari config PERMANENT_SESSION_LIFETIME)
"""

from functools import wraps
from datetime import timedelta

from flask import session, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from database import get_db_connection
from modules.audit_logger import catat_log


def ensure_default_users():
    """
    Membuat akun admin & operator default jika tabel users masih kosong.
    Dipanggil sekali saat app pertama kali start (lihat app.py).
    """
    conn = get_db_connection()
    total = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
    conn.close()

    if total == 0:
        buat_user(Config.DEFAULT_ADMIN_USERNAME, Config.DEFAULT_ADMIN_PASSWORD, role="admin")
        buat_user(Config.DEFAULT_OPERATOR_USERNAME, Config.DEFAULT_OPERATOR_PASSWORD, role="operator")


def buat_user(username, password, role="operator"):
    """Membuat user baru dengan password ter-hash (dipakai saat setup awal / seed)."""
    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )
    conn.commit()
    conn.close()


def username_sudah_dipakai(username):
    """Cek apakah username sudah terdaftar (dipakai validasi form Tambah Pengguna)."""
    conn = get_db_connection()
    user = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user is not None


def ambil_semua_user():
    """Daftar seluruh user untuk halaman Manajemen Pengguna (khusus admin)."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT id, username, role, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def hapus_user(user_id):
    """Menghapus user berdasarkan id (khusus admin, tidak bisa hapus diri sendiri - dicek di route)."""
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def ganti_role_user(user_id, role_baru):
    """Mengubah role seorang user antara admin/operator."""
    conn = get_db_connection()
    conn.execute("UPDATE users SET role = ? WHERE id = ?", (role_baru, user_id))
    conn.commit()
    conn.close()


def verifikasi_login(username, password):
    """
    Mengecek kredensial. Mengembalikan dict user jika valid, None jika tidak.
    """
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()

    if user is None:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return dict(user)


def login_user_session(user):
    """Menyimpan info user ke session Flask setelah login berhasil."""
    session.permanent = True
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    catat_log(user["id"], "LOGIN", "users", user["id"], f"Login sebagai {user['role']}")


def logout_user_session():
    """Menghapus session saat logout."""
    user_id = session.get("user_id")
    if user_id:
        catat_log(user_id, "LOGOUT", "users", user_id, "Logout")
    session.clear()


def current_user():
    """Mengembalikan info user yang sedang login (dari session), atau None."""
    if "user_id" not in session:
        return None
    return {
        "id": session.get("user_id"),
        "username": session.get("username"),
        "role": session.get("role"),
    }


def login_required(view_func):
    """Decorator: halaman hanya bisa diakses jika sudah login."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def role_required(*roles):
    """
    Decorator: halaman hanya bisa diakses oleh role tertentu.
    Contoh pemakaian: @role_required('admin')
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan login terlebih dahulu.", "error")
                return redirect(url_for("auth.login", next=request.path))
            if session.get("role") not in roles:
                flash("Anda tidak memiliki akses untuk halaman ini.", "error")
                return redirect(url_for("main.index"))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator