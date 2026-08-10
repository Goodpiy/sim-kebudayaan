"""
modules/analytics_engine.py
=============================
Modul 6: Visual Analytics.
Mengolah data mentah dari tabel `assets` & `simulasi_bencana` menjadi
struktur siap-pakai untuk Chart.js di sisi frontend (statistik.html).
"""

from database import get_db_connection


def get_stat_cards():
    """Angka ringkasan untuk kartu statistik di dashboard."""
    conn = get_db_connection()
    total_aset = conn.execute("SELECT COUNT(*) c FROM assets").fetchone()["c"]
    total_bahaya = conn.execute(
        "SELECT COUNT(*) c FROM assets WHERE status_risiko = 'Bahaya'"
    ).fetchone()["c"]
    total_waspada = conn.execute(
        "SELECT COUNT(*) c FROM assets WHERE status_risiko = 'Waspada'"
    ).fetchone()["c"]
    total_simulasi = conn.execute("SELECT COUNT(*) c FROM simulasi_bencana").fetchone()["c"]
    conn.close()

    return {
        "total_aset": total_aset,
        "total_bahaya": total_bahaya,
        "total_waspada": total_waspada,
        "total_simulasi": total_simulasi,
    }


def get_sebaran_kerentanan_per_provinsi():
    """Data untuk bar chart: jumlah aset berisiko per provinsi."""
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT provinsi,
               SUM(CASE WHEN status_risiko = 'Bahaya' THEN 1 ELSE 0 END) AS bahaya,
               SUM(CASE WHEN status_risiko = 'Waspada' THEN 1 ELSE 0 END) AS waspada,
               SUM(CASE WHEN status_risiko = 'Aman' THEN 1 ELSE 0 END) AS aman
        FROM assets
        GROUP BY provinsi
        ORDER BY bahaya DESC
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_distribusi_kategori():
    """Data untuk pie chart: proporsi jenis/kategori aset cagar budaya."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT kategori, COUNT(*) AS jumlah FROM assets GROUP BY kategori"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_tren_simulasi_bulanan():
    """Data untuk line chart: jumlah simulasi bencana dijalankan per bulan."""
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT strftime('%Y-%m', created_at) AS bulan, COUNT(*) AS jumlah
        FROM simulasi_bencana
        GROUP BY bulan
        ORDER BY bulan
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
