"""
routes/api_routes.py
======================
Blueprint khusus endpoint JSON (dipakai oleh Chart.js / fetch() di frontend).
Dipisah dari routes lain agar konvensi REST/API tetap rapi.
"""

from flask import Blueprint, jsonify, request

from database import get_db_connection
from modules.analytics_engine import (
    get_stat_cards,
    get_sebaran_kerentanan_per_provinsi,
    get_distribusi_kategori,
    get_tren_simulasi_bulanan,
)
from modules.audit_logger import ambil_log_terbaru
from modules.auth import login_required

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/stats")
@login_required
def api_stats():
    try:
        return jsonify({"success": True, "data": get_stat_cards()}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api_bp.route("/chart/sebaran-provinsi")
@login_required
def api_chart_sebaran():
    try:
        return jsonify({"success": True, "data": get_sebaran_kerentanan_per_provinsi()}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api_bp.route("/chart/distribusi-kategori")
@login_required
def api_chart_distribusi():
    try:
        return jsonify({"success": True, "data": get_distribusi_kategori()}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api_bp.route("/chart/tren-simulasi")
@login_required
def api_chart_tren():
    try:
        return jsonify({"success": True, "data": get_tren_simulasi_bulanan()}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api_bp.route("/search")
@login_required
def api_search():
    """
    Global Search / Command Palette: mencari aset berdasarkan nama,
    kategori, atau provinsi. Dipakai oleh Ctrl+K command palette.
    """
    try:
        q = request.args.get("q", "").strip()
        if not q or len(q) < 2:
            return jsonify({"success": True, "data": []}), 200

        conn = get_db_connection()
        hasil = conn.execute(
            """
            SELECT id, nama_situs, kategori, provinsi, status_risiko
            FROM assets
            WHERE nama_situs LIKE ? OR kategori LIKE ? OR provinsi LIKE ?
            ORDER BY nama_situs
            LIMIT 8
            """,
            (f"%{q}%", f"%{q}%", f"%{q}%"),
        ).fetchall()
        conn.close()
        return jsonify({"success": True, "data": [dict(r) for r in hasil]}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api_bp.route("/notifications")
@login_required
def api_notifications():
    """
    Notification Center: gabungan aset berstatus Bahaya/Waspada terbaru
    + aktivitas sistem terbaru (backup, restore, dsb) untuk dropdown bell.
    """
    try:
        conn = get_db_connection()
        aset_kritis = conn.execute(
            """
            SELECT id, nama_situs, status_risiko, updated_at
            FROM assets
            WHERE status_risiko IN ('Bahaya', 'Waspada')
            ORDER BY updated_at DESC
            LIMIT 5
            """
        ).fetchall()
        conn.close()

        aktivitas = ambil_log_terbaru(5)

        notifikasi = []
        for a in aset_kritis:
            notifikasi.append({
                "tipe": "aset",
                "judul": f"{a['nama_situs']} berstatus {a['status_risiko']}",
                "waktu": a["updated_at"],
                "url": f"/detail/{a['id']}",
                "level": "danger" if a["status_risiko"] == "Bahaya" else "warning",
            })
        for log in aktivitas:
            notifikasi.append({
                "tipe": "sistem",
                "judul": f"{log['aksi']} pada {log['entitas']}",
                "waktu": log["created_at"],
                "url": "/pengaturan",
                "level": "info",
            })

        notifikasi.sort(key=lambda x: x["waktu"], reverse=True)
        return jsonify({"success": True, "data": notifikasi[:8]}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
