"""
routes/simulator_routes.py
============================
Blueprint untuk Modul 1 & 4: Simulator Bencana Interaktif + GIS Spatial Mapping.
"""

from flask import Blueprint, render_template, request, jsonify

from database import get_db_connection
from modules.simulator_engine import simulasikan_dampak
from modules.audit_logger import catat_log
from modules.auth import login_required

simulator_bp = Blueprint("simulator", __name__)


@simulator_bp.route("/simulator")
@login_required
def simulator_page():
    """Halaman peta interaktif Leaflet.js dengan seluruh titik aset."""
    try:
        conn = get_db_connection()
        aset = conn.execute(
            "SELECT id, nama_situs, kategori, latitude, longitude, status_risiko FROM assets"
        ).fetchall()
        conn.close()
        return render_template("simulator.html", daftar_aset=[dict(a) for a in aset])
    except Exception as e:
        return render_template("simulator.html", daftar_aset=[], error=str(e)), 200


@simulator_bp.route("/api/simulator/jalankan", methods=["POST"])
@login_required
def jalankan_simulasi():
    """
    API inti Modul 1: menerima titik pusat bencana + radius,
    mengembalikan daftar aset terdampak beserta indeks kerentanan.
    """
    try:
        payload = request.get_json(force=True) or {}

        lat = float(payload.get("latitude"))
        lon = float(payload.get("longitude"))
        radius_km = float(payload.get("radius_km", 5))
        jenis_bencana = payload.get("jenis_bencana", "Gempa")

        radius_km = max(1, min(10, radius_km))  # clamp 1-10 km sesuai spesifikasi

        conn = get_db_connection()
        semua_aset = conn.execute(
            "SELECT id, nama_situs, latitude, longitude FROM assets"
        ).fetchall()

        hasil = simulasikan_dampak(
            lat, lon, radius_km, jenis_bencana, [dict(a) for a in semua_aset]
        )

        for item in hasil:
            conn.execute(
                """
                INSERT INTO simulasi_bencana
                    (asset_id, jenis_bencana, radius_km, indeks_kerentanan, catatan)
                VALUES (?, ?, ?, ?, ?)
                """,
                (item["asset_id"], jenis_bencana, radius_km, item["indeks_kerentanan"], "Auto simulasi"),
            )
            conn.execute(
                "UPDATE assets SET status_risiko = ?, updated_at = datetime('now') WHERE id = ?",
                (item["status"], item["asset_id"]),
            )
        conn.commit()
        conn.close()

        catat_log(
            None, "CREATE", "simulasi_bencana", None,
            f"Simulasi {jenis_bencana} radius {radius_km}km, {len(hasil)} aset terdampak"
        )

        return jsonify(
            {
                "success": True,
                "radius_km": radius_km,
                "jenis_bencana": jenis_bencana,
                "jumlah_terdampak": len(hasil),
                "aset_terdampak": hasil,
            }
        ), 200

    except (TypeError, ValueError) as e:
        return jsonify({"success": False, "error": f"Input tidak valid: {e}"}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
