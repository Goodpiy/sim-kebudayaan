"""
modules/pdf_generator.py
=========================
Modul 3: SOP Rescue & PDF Generator.
Menghasilkan dokumen resmi Rencana Evakuasi (SOP) untuk sebuah aset cagar budaya,
memakai library ReportLab (ringan, tanpa dependensi berat seperti wkhtmltopdf).
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from config import Config


def _styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="JudulSOP",
            fontSize=16,
            leading=20,
            spaceAfter=12,
            textColor=colors.HexColor("#0F172A"),
            alignment=1,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubJudul",
            fontSize=11,
            textColor=colors.HexColor("#0D9488"),
            spaceAfter=8,
        )
    )
    return styles


def generate_sop_pdf(asset: dict, simulasi: dict | None = None) -> str:
    """
    Membuat file PDF SOP Evakuasi untuk satu aset.

    Params:
        asset (dict): data aset dari tabel `assets`
        simulasi (dict|None): hasil simulasi terakhir (opsional), untuk
                               mencantumkan radius & tingkat kerentanan.

    Returns:
        str: path file PDF yang dihasilkan (relatif terhadap static/).
    """
    os.makedirs(Config.PDF_OUTPUT_FOLDER, exist_ok=True)

    filename = f"SOP_{asset['id']}_{asset['nama_situs'].replace(' ', '_')}.pdf"
    filepath = os.path.join(Config.PDF_OUTPUT_FOLDER, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )
    styles = _styles()
    story = []

    story.append(Paragraph(Config.INSTANSI_NAME.upper(), styles["SubJudul"]))
    story.append(Paragraph("STANDAR OPERASIONAL PROSEDUR (SOP)", styles["JudulSOP"]))
    story.append(Paragraph("RENCANA EVAKUASI CAGAR BUDAYA", styles["JudulSOP"]))
    story.append(Spacer(1, 0.5 * cm))

    data_table = [
        ["Nama Situs", asset.get("nama_situs", "-")],
        ["Kategori", asset.get("kategori", "-")],
        ["Provinsi / Kabupaten", f"{asset.get('provinsi', '-')} / {asset.get('kabupaten', '-')}"],
        ["Koordinat", f"{asset.get('latitude')}, {asset.get('longitude')}"],
        ["Status Risiko", asset.get("status_risiko", "-")],
    ]

    if simulasi:
        data_table.append(["Jenis Bencana Simulasi", simulasi.get("jenis_bencana", "-")])
        data_table.append(["Radius Dampak", f"{simulasi.get('radius_km', '-')} km"])
        data_table.append(["Indeks Kerentanan", str(simulasi.get("indeks_kerentanan", "-"))])

    tbl = Table(data_table, colWidths=[5 * cm, 10 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 0.8 * cm))

    story.append(Paragraph("Langkah Evakuasi Standar:", styles["SubJudul"]))
    langkah = [
        "1. Aktifkan sistem peringatan dini di lokasi situs.",
        "2. Amankan artefak bernilai tinggi ke titik penyimpanan darurat terdekat.",
        "3. Evakuasi personel dan pengunjung menuju titik kumpul yang telah ditentukan.",
        "4. Hubungi BPBD setempat dan Pusdatin Kebudayaan untuk koordinasi lanjutan.",
        "5. Dokumentasikan kondisi aset pasca-kejadian untuk laporan audit SPBE.",
    ]
    for baris in langkah:
        story.append(Paragraph(baris, styles["Normal"]))
        story.append(Spacer(1, 0.15 * cm))

    story.append(Spacer(1, 1 * cm))
    story.append(
        Paragraph(
            f"Dokumen dibuat otomatis oleh SIM-BUDAYA pada {datetime.now().strftime('%d %B %Y %H:%M')}",
            styles["Normal"],
        )
    )

    doc.build(story)
    return filepath
