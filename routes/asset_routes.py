"""
routes/asset_routes.py
========================
Blueprint untuk Modul 2 & 3: Management Aset Cagar Budaya (Full CRUD)
dan Export PDF SOP Rescue.
"""

import os
import zipfile
import io
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, jsonify

from config import Config
from database import get_db_connection
from modules.pdf_generator import generate_sop_pdf
from modules.audit_logger import catat_log
from modules.auth import login_required, role_required

asset_bp = Blueprint("asset", __name__)


def _allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


@asset_bp.route("/katalog")
@login_required
def katalog():
    """Modul 5: Search & Filter Advanced pada katalog cagar budaya."""
    try:
        q = request.args.get("q", "").strip()
        status = request.args.get("status", "")
        provinsi = request.args.get("provinsi", "")

        query = "SELECT * FROM assets WHERE 1=1"
        params = []

        if q:
            query += " AND nama_situs LIKE ?"
            params.append(f"%{q}%")
        if status:
            query += " AND status_risiko = ?"
            params.append(status)
        if provinsi:
            query += " AND provinsi = ?"
            params.append(provinsi)

        query += " ORDER BY updated_at DESC"

        conn = get_db_connection()
        aset = conn.execute(query, params).fetchall()
        daftar_provinsi = conn.execute(
            "SELECT DISTINCT provinsi FROM assets ORDER BY provinsi"
        ).fetchall()
        conn.close()

        return render_template(
            "katalog.html",
            daftar_aset=[dict(a) for a in aset],
            daftar_provinsi=[p["provinsi"] for p in daftar_provinsi],
            filter_q=q, filter_status=status, filter_provinsi=provinsi,
        )
    except Exception as e:
        return render_template(
            "katalog.html", daftar_aset=[], daftar_provinsi=[],
            filter_q="", filter_status="", filter_provinsi="", error=str(e)
        ), 200


@asset_bp.route("/tambah", methods=["GET", "POST"])
@role_required("admin")
def tambah():
    """Modul 2: Form Full CRUD (Create) + Lat/Long Coordinate Picker."""
    if request.method == "GET":
        return render_template("tambah.html", aset=None)

    try:
        nama_situs = request.form.get("nama_situs", "").strip()
        kategori = request.form.get("kategori", "").strip()
        provinsi = request.form.get("provinsi", "").strip()
        kabupaten = request.form.get("kabupaten", "").strip()
        latitude = float(request.form.get("latitude"))
        longitude = float(request.form.get("longitude"))
        deskripsi = request.form.get("deskripsi", "").strip()

        if not nama_situs or not kategori or not provinsi:
            flash("Nama situs, kategori, dan provinsi wajib diisi.", "error")
            return redirect(url_for("asset.tambah"))

        foto_path = None
        file = request.files.get("foto")
        if file and file.filename and _allowed_file(file.filename):
            filename = secure_filename(file.filename)
            os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
            save_path = os.path.join(Config.UPLOAD_FOLDER, filename)
            file.save(save_path)
            foto_path = f"uploads/{filename}"

        conn = get_db_connection()
        cur = conn.execute(
            """
            INSERT INTO assets
                (nama_situs, kategori, provinsi, kabupaten, latitude, longitude, deskripsi, foto_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (nama_situs, kategori, provinsi, kabupaten, latitude, longitude, deskripsi, foto_path),
        )
        new_id = cur.lastrowid
        conn.commit()
        conn.close()

        catat_log(None, "CREATE", "assets", new_id, f"Menambah aset: {nama_situs}")
        flash("Aset cagar budaya berhasil ditambahkan.", "success")
        return redirect(url_for("asset.detail", asset_id=new_id))

    except (TypeError, ValueError):
        flash("Koordinat tidak valid.", "error")
        return redirect(url_for("asset.tambah"))
    except Exception as e:
        flash(f"Terjadi kesalahan: {e}", "error")
        return redirect(url_for("asset.tambah"))


@asset_bp.route("/detail/<int:asset_id>")
@login_required
def detail(asset_id):
    """Modul 2/3: Detail Aset & tombol Export PDF SOP Rescue."""
    try:
        conn = get_db_connection()
        aset = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        simulasi_terakhir = conn.execute(
            "SELECT * FROM simulasi_bencana WHERE asset_id = ? ORDER BY created_at DESC LIMIT 1",
            (asset_id,),
        ).fetchone()
        conn.close()

        if aset is None:
            flash("Aset tidak ditemukan.", "error")
            return redirect(url_for("asset.katalog"))

        return render_template(
            "detail.html",
            aset=dict(aset),
            simulasi=dict(simulasi_terakhir) if simulasi_terakhir else None,
        )
    except Exception as e:
        flash(f"Terjadi kesalahan: {e}", "error")
        return redirect(url_for("asset.katalog"))


@asset_bp.route("/detail/<int:asset_id>/export-pdf")
@login_required
def export_pdf(asset_id):
    """Modul 3: Trigger PDF Generator untuk dokumen SOP evakuasi resmi."""
    try:
        conn = get_db_connection()
        aset = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        simulasi = conn.execute(
            "SELECT * FROM simulasi_bencana WHERE asset_id = ? ORDER BY created_at DESC LIMIT 1",
            (asset_id,),
        ).fetchone()
        conn.close()

        if aset is None:
            flash("Aset tidak ditemukan.", "error")
            return redirect(url_for("asset.katalog"))

        filepath = generate_sop_pdf(dict(aset), dict(simulasi) if simulasi else None)
        catat_log(None, "CREATE", "pdf_sop", asset_id, "Export SOP PDF")
        return send_file(filepath, as_attachment=True)
    except Exception as e:
        flash(f"Gagal membuat PDF: {e}", "error")
        return redirect(url_for("asset.detail", asset_id=asset_id))


@asset_bp.route("/api/aset/<int:asset_id>", methods=["DELETE"])
@role_required("admin")
def hapus_aset(asset_id):
    try:
        conn = get_db_connection()
        conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        conn.commit()
        conn.close()
        catat_log(None, "DELETE", "assets", asset_id, "Hapus aset")
        return jsonify({"success": True}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@asset_bp.route("/katalog/batch-export-sop", methods=["POST"])
@login_required
def batch_export_sop():
    """
    Report Builder: generate SOP PDF untuk banyak aset sekaligus,
    dibungkus jadi satu file ZIP siap download.
    """
    try:
        payload = request.get_json(force=True) or {}
        asset_ids = payload.get("asset_ids", [])

        if not asset_ids or not isinstance(asset_ids, list):
            return jsonify({"success": False, "error": "Tidak ada aset yang dipilih."}), 400

        conn = get_db_connection()
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            berhasil = 0
            for asset_id in asset_ids:
                aset = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
                if aset is None:
                    continue
                simulasi = conn.execute(
                    "SELECT * FROM simulasi_bencana WHERE asset_id = ? ORDER BY created_at DESC LIMIT 1",
                    (asset_id,),
                ).fetchone()

                pdf_path = generate_sop_pdf(dict(aset), dict(simulasi) if simulasi else None)
                arcname = os.path.basename(pdf_path)
                zf.write(pdf_path, arcname=arcname)
                berhasil += 1

        conn.close()
        zip_buffer.seek(0)

        catat_log(None, "CREATE", "batch_pdf_sop", None, f"Batch export {berhasil} SOP PDF")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return send_file(
            zip_buffer,
            mimetype="application/zip",
            as_attachment=True,
            download_name=f"SOP_Batch_{timestamp}.zip",
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
