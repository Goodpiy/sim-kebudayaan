"""
modules/audit_logger.py
=========================
Modul 7: Standarisasi SPBE & Audit Trail.
Setiap perubahan data penting (create/update/delete/login/backup) dicatat
ke tabel `audit_log` agar sesuai prinsip akuntabilitas SPBE.
"""

from flask import request
from database import get_db_connection


def catat_log(user_id, aksi, entitas, entitas_id=None, detail=None):
    """
    Mencatat satu baris audit trail.

    Params:
        user_id (int|None): id pengguna yang melakukan aksi (None jika sistem)
        aksi (str): 'CREATE' | 'UPDATE' | 'DELETE' | 'LOGIN' | 'BACKUP' | dst
        entitas (str): nama tabel/objek yang terpengaruh, mis. 'assets'
        entitas_id (int|None): id baris yang terpengaruh
        detail (str|None): keterangan tambahan (opsional)
    """
    try:
        ip = request.remote_addr if request else None
    except RuntimeError:
        # Dipanggil di luar application context (mis. dari script CLI)
        ip = None

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO audit_log (user_id, aksi, entitas, entitas_id, detail, ip_address)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, aksi, entitas, entitas_id, detail, ip),
    )
    conn.commit()
    conn.close()


def ambil_log_terbaru(limit=100):
    """Mengambil log audit terbaru untuk ditampilkan di pengaturan.html."""
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT audit_log.*, users.username
        FROM audit_log
        LEFT JOIN users ON users.id = audit_log.user_id
        ORDER BY audit_log.created_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
