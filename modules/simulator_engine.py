"""
modules/simulator_engine.py
============================
Algoritma matematika untuk Modul 1: Simulator Bencana Interaktif.

Berisi:
- Perhitungan jarak antar koordinat (Haversine formula)
- Penentuan aset yang masuk dalam radius bencana
- Perhitungan Indeks Kerentanan sederhana (0.0 - 1.0)
"""

import math

# Bobot dasar tiap jenis bencana terhadap cagar budaya (referensi internal Pusdatin)
BOBOT_BENCANA = {
    "Gempa": 0.9,
    "Tsunami": 0.95,
    "Banjir": 0.7,
    "Longsor": 0.75,
    "Kebakaran": 0.6,
}


def haversine_distance_km(lat1, lon1, lat2, lon2):
    """
    Menghitung jarak great-circle antara dua titik koordinat bumi (dalam km)
    menggunakan formula Haversine.
    """
    r = 6371.0  # radius bumi dalam km

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return r * c


def hitung_indeks_kerentanan(jarak_km, radius_km, jenis_bencana):
    """
    Indeks kerentanan (0.0 aman - 1.0 sangat rentan).
    Semakin dekat aset ke titik pusat bencana relatif terhadap radius,
    semakin tinggi indeksnya. Dikalikan bobot jenis bencana.
    """
    if radius_km <= 0:
        return 0.0

    proximity_ratio = max(0.0, 1 - (jarak_km / radius_km))
    bobot = BOBOT_BENCANA.get(jenis_bencana, 0.7)

    indeks = round(proximity_ratio * bobot, 3)
    return min(indeks, 1.0)


def klasifikasi_status(indeks_kerentanan):
    """Mengubah nilai indeks numerik menjadi label status risiko."""
    if indeks_kerentanan >= 0.66:
        return "Bahaya"
    elif indeks_kerentanan >= 0.33:
        return "Waspada"
    return "Aman"


def simulasikan_dampak(pusat_lat, pusat_lon, radius_km, jenis_bencana, daftar_aset):
    """
    Fungsi utama simulasi: mengecek semua aset terhadap satu titik pusat bencana.

    Params:
        pusat_lat, pusat_lon (float): titik pusat simulasi bencana
        radius_km (float): radius dampak (1-10 km sesuai spesifikasi)
        jenis_bencana (str): salah satu dari BOBOT_BENCANA
        daftar_aset (list[dict]): list aset dari database, tiap dict punya
            'id', 'nama_situs', 'latitude', 'longitude'

    Returns:
        list[dict]: aset yang terdampak beserta jarak & indeks kerentanan,
                    diurutkan dari yang paling rentan.
    """
    hasil = []

    for aset in daftar_aset:
        jarak = haversine_distance_km(
            pusat_lat, pusat_lon, aset["latitude"], aset["longitude"]
        )

        if jarak <= radius_km:
            indeks = hitung_indeks_kerentanan(jarak, radius_km, jenis_bencana)
            hasil.append(
                {
                    "asset_id": aset["id"],
                    "nama_situs": aset["nama_situs"],
                    "jarak_km": round(jarak, 2),
                    "indeks_kerentanan": indeks,
                    "status": klasifikasi_status(indeks),
                }
            )

    hasil.sort(key=lambda x: x["indeks_kerentanan"], reverse=True)
    return hasil
