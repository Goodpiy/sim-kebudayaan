"""
routes/auth_routes.py
=======================
Blueprint untuk Modul 8: halaman Login & Logout.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash

from modules.auth import (
    verifikasi_login, login_user_session, logout_user_session, current_user,
    buat_user, username_sudah_dipakai,
)
from modules.audit_logger import catat_log

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("main.index"))

    if request.method == "GET":
        return render_template("login.html")

    try:
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        next_url = request.form.get("next") or url_for("main.index")

        if not username or not password:
            flash("Username dan password wajib diisi.", "error")
            return render_template("login.html")

        user = verifikasi_login(username, password)
        if user is None:
            flash("Username atau password salah.", "error")
            return render_template("login.html")

        login_user_session(user)
        flash(f"Selamat datang, {user['username']}.", "success")
        return redirect(next_url)

    except Exception as e:
        flash(f"Terjadi kesalahan saat login: {e}", "error")
        return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    Modul 8: Pendaftaran akun mandiri (self-service).
    Demi keamanan, akun yang mendaftar sendiri lewat halaman ini
    SELALU dibuat dengan role 'operator' -- role 'admin' hanya bisa
    diberikan lewat halaman Kelola Pengguna oleh admin yang sudah login.
    """
    if current_user():
        return redirect(url_for("main.index"))

    if request.method == "GET":
        return render_template("register.html")

    try:
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        konfirmasi = request.form.get("konfirmasi_password", "")

        if not username or not password:
            flash("Username dan password wajib diisi.", "error")
            return render_template("register.html")

        if len(username) < 3:
            flash("Username minimal 3 karakter.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password minimal 6 karakter.", "error")
            return render_template("register.html")

        if password != konfirmasi:
            flash("Konfirmasi password tidak cocok.", "error")
            return render_template("register.html")

        if username_sudah_dipakai(username):
            flash(f"Username '{username}' sudah dipakai, pilih username lain.", "error")
            return render_template("register.html")

        buat_user(username, password, role="operator")
        catat_log(None, "CREATE", "users", None, f"Pendaftaran akun mandiri: {username} (operator)")

        flash("Akun berhasil dibuat. Silakan login.", "success")
        return redirect(url_for("auth.login"))

    except Exception as e:
        flash(f"Terjadi kesalahan saat mendaftar: {e}", "error")
        return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    logout_user_session()
    flash("Anda telah logout.", "success")
    return redirect(url_for("auth.login"))
