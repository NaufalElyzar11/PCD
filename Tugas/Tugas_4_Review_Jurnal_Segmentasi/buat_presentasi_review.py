"""Generator slide presentasi PDF (16:9) untuk Tugas 4: Review 4 Paper Segmentasi PCB.

Seluruh data, angka, dan rujukan diambil langsung dari dokumen ulasan:
Review_4_Paper_Segmentasi_PCB_Naufal_Elyzar.docx

Nama : Naufal Elyzar
NIM  : 2310817210019
"""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


BASE_DIR = Path(__file__).resolve().parent
PDF_PATH = BASE_DIR / "Presentasi_Review_Segmentasi_PCB_Naufal_Elyzar.pdf"

PAGE_W, PAGE_H = 13.333 * inch, 7.5 * inch

NAVY = colors.HexColor("#1B2A4A")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
ACCENT = colors.HexColor("#0F766E")
BG_LIGHT = colors.HexColor("#F8FAFC")
LINE_GRAY = colors.HexColor("#CBD5E1")
WHITE = colors.white


def draw_wrapped_text(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    font_name: str = "Helvetica",
    font_size: float = 12.5,
    leading: float = 18,
    color=SLATE,
) -> float:
    c.setFont(font_name, font_size)
    c.setFillColor(color)
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def draw_header_footer(c: canvas.Canvas, title: str, subtitle: str, num: int, total: int) -> None:
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    c.setFillColor(NAVY)
    c.rect(0, PAGE_H - 1.15 * inch, PAGE_W, 1.15 * inch, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.rect(0, PAGE_H - 1.20 * inch, PAGE_W, 0.05 * inch, fill=1, stroke=0)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 21)
    c.drawString(0.65 * inch, PAGE_H - 0.60 * inch, title)
    c.setFont("Helvetica", 11.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.65 * inch, PAGE_H - 0.93 * inch, subtitle)

    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(0.75)
    c.line(0.65 * inch, 0.55 * inch, PAGE_W - 0.65 * inch, 0.55 * inch)
    c.setFont("Helvetica", 9.5)
    c.setFillColor(MUTED)
    c.drawString(0.65 * inch, 0.30 * inch, "Pengolahan Citra Digital | Tugas 4 Review Jurnal Segmentasi | Naufal Elyzar (2310817210019)")
    c.drawRightString(PAGE_W - 0.65 * inch, 0.30 * inch, f"{num} / {total}")


def draw_paper_slide(
    c: canvas.Canvas,
    slide_num: int,
    total_slides: int,
    heading: str,
    paper_title: str,
    journal: str,
    meta_pairs: list[tuple[str, str]],
    highlights: list[str],
    catatan: str,
) -> None:
    draw_header_footer(c, heading, journal, slide_num, total_slides)

    y = PAGE_H - 1.62 * inch
    y = draw_wrapped_text(
        c,
        paper_title,
        0.65 * inch,
        y,
        PAGE_W - 1.3 * inch,
        font_name="Helvetica-Bold",
        font_size=14.5,
        leading=20,
        color=NAVY,
    )

    # Panel kiri: ringkasan kolom tabel tugas.
    left_x = 0.65 * inch
    left_w = 4.45 * inch
    panel_top = y - 0.18 * inch
    panel_bottom = 0.92 * inch
    c.setFillColor(BG_LIGHT)
    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(1)
    c.roundRect(left_x, panel_bottom, left_w, panel_top - panel_bottom, 6, fill=1, stroke=1)

    py = panel_top - 0.35 * inch
    for k, v in meta_pairs:
        c.setFont("Helvetica-Bold", 10.5)
        c.setFillColor(ACCENT)
        c.drawString(left_x + 0.22 * inch, py, k)
        py -= 0.22 * inch
        py = draw_wrapped_text(
            c,
            v,
            left_x + 0.22 * inch,
            py,
            left_w - 0.44 * inch,
            font_name="Helvetica",
            font_size=11.0,
            leading=15.5,
            color=SLATE,
        )
        py -= 0.14 * inch

    # Panel kanan: metode, hasil, dan catatan kritis.
    right_x = left_x + left_w + 0.40 * inch
    right_w = PAGE_W - right_x - 0.65 * inch
    ry = panel_top - 0.10 * inch

    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(NAVY)
    c.drawString(right_x, ry, "Metode dan Hasil Utama")
    ry -= 0.30 * inch

    for item in highlights:
        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(right_x + 0.05 * inch, ry, "-")
        ry = draw_wrapped_text(
            c,
            item,
            right_x + 0.25 * inch,
            ry,
            right_w - 0.30 * inch,
            font_name="Helvetica",
            font_size=11.5,
            leading=16.5,
            color=SLATE,
        )
        ry -= 0.10 * inch

    ry -= 0.10 * inch
    c.setFont("Helvetica-Bold", 12.5)
    c.setFillColor(NAVY)
    c.drawString(right_x, ry, "Catatan Evaluasi")
    ry -= 0.25 * inch
    draw_wrapped_text(
        c,
        catatan,
        right_x,
        ry,
        right_w,
        font_name="Helvetica",
        font_size=11.5,
        leading=16.5,
        color=SLATE,
    )
    c.showPage()


def build_slides() -> None:
    total = 9
    c = canvas.Canvas(str(PDF_PATH), pagesize=(PAGE_W, PAGE_H))

    # Slide 1: Sampul
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.rect(0.85 * inch, 5.05 * inch, 1.45 * inch, 0.08 * inch, fill=1, stroke=0)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 32)
    c.drawString(0.85 * inch, 4.35 * inch, "Review 4 Artikel Ilmiah Segmentasi Citra PCB")
    c.setFont("Helvetica", 17)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, 3.82 * inch, "Penerapan Segmentasi Piksel untuk Deteksi Cacat pada Papan Sirkuit Cetak (2024-2025)")

    c.setFont("Helvetica-Bold", 13.5)
    c.setFillColor(WHITE)
    c.drawString(0.85 * inch, 2.35 * inch, "Disusun oleh: Naufal Elyzar")
    c.setFont("Helvetica", 12.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, 2.02 * inch, "NIM: 2310817210019  |  Pengolahan Citra Digital (Tugas 4)")
    c.drawString(0.85 * inch, 1.69 * inch, "Sumber: 4 Artikel Jurnal Terindeks Scopus (Rentang Tahun 2024-2025)")
    c.showPage()

    # Slide 2: Konteks dan Alasan Pemilihan Segmentasi
    draw_header_footer(
        c,
        "Latar Belakang: Mengapa Segmentasi pada PCB?",
        "Perbedaan deteksi objek biasa dengan segmentasi tingkat piksel pada inspeksi manufaktur",
        2,
        total,
    )
    y = PAGE_H - 1.75 * inch
    y = draw_wrapped_text(
        c,
        "Selama proses produksi papan sirkuit cetak (PCB), cacat kecil dapat muncul pada jalur tembaga, komponen, maupun sambungan solder. Sebagian cacat terlalu halus untuk pemeriksaan visual manual, sehingga diperlukan inspeksi berbasis citra kamera optik atau sinar-X.",
        0.65 * inch,
        y,
        PAGE_W - 1.3 * inch,
        font_size=13.5,
        leading=20,
    )

    cards = [
        (
            "Presisi Tingkat Piksel",
            "Berbeda dari deteksi objek yang hanya memberi kotak pembatas, segmentasi memisahkan area cacat hingga tingkat piksel sehingga bentuk dan luas cacat terukur jelas.",
        ),
        (
            "Keragaman Modalitas Citra",
            "Keempat artikel mencakup foto optik permukaan PCB, citra sinar-X untuk rongga internal solder, kamera CCD jalur produksi, dan kamera line-scan industri.",
        ),
        (
            "Kriteria Pemilihan Jurnal",
            "Empat artikel terbit pada 2024-2025 (dalam 5 tahun terakhir) pada jurnal yang mencantumkan pengindeksan Scopus: Applied Sciences, Scientific Reports, IEEE/CAA JAS, dan Sensors.",
        ),
    ]
    bw = (PAGE_W - 1.9 * inch) / 3.0
    for idx, (ctitle, cbody) in enumerate(cards):
        bx = 0.65 * inch + idx * (bw + 0.3 * inch)
        c.setFillColor(BG_LIGHT)
        c.setStrokeColor(LINE_GRAY)
        c.roundRect(bx, 1.35 * inch, bw, 3.15 * inch, 6, fill=1, stroke=1)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 13.5)
        c.drawString(bx + 0.22 * inch, 4.05 * inch, ctitle)
        draw_wrapped_text(c, cbody, bx + 0.22 * inch, 3.65 * inch, bw - 0.44 * inch, font_size=11.8, leading=17.5)
    c.showPage()

    # Slide 3: Tabel Analisis Sesuai Format Tugas
    draw_header_footer(
        c,
        "Tabel Analisis Penggunaan Segmentasi (Format Tugas)",
        "Ringkasan Objek, Citra, Kegunaan Segmentasi, dan Acuan yang Digunakan dari keempat paper",
        3,
        total,
    )
    table_rows = [
        ("Penelitian", "Objek", "Citra", "Kegunaan Segmentasi", "Acuan yang Digunakan"),
        (
            "Li & Liu (2024)",
            "Cacat solder",
            "Foto optik permukaan PCB",
            "Menandai area solder bermasalah",
            "Intensitas, tekstur, bentuk, kontur",
        ),
        (
            "Kong dkk. (2024)",
            "Rongga solder (void)",
            "Citra sinar-X chip LED",
            "Memisahkan rongga & mengukur luasnya",
            "Keabuan, tepi samar, bentuk rongga",
        ),
        (
            "Li dkk. (2024)",
            "Susunan & cacat PCBA",
            "Citra CCD jalur produksi",
            "Memetakan komponen utk cek geometris",
            "Posisi, bentuk, susunan komponen",
        ),
        (
            "Guo dkk. (2025)",
            "Cacat permukaan PCB",
            "Citra line-scan industri",
            "Menandai cacat kecil & batasnya",
            "Tekstur, garis, tepi, pola spasial",
        ),
    ]
    col_x = [0.65 * inch, 2.35 * inch, 4.45 * inch, 6.95 * inch, 10.05 * inch]
    col_w = [1.60 * inch, 2.00 * inch, 2.40 * inch, 3.00 * inch, 2.60 * inch]
    row_y = PAGE_H - 1.75 * inch
    for r_idx, row in enumerate(table_rows):
        rh = 0.55 * inch if r_idx == 0 else 0.92 * inch
        if r_idx == 0:
            c.setFillColor(NAVY)
            c.rect(0.65 * inch, row_y - rh + 0.18 * inch, PAGE_W - 1.3 * inch, rh, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 11.5)
            for cx, cell in zip(col_x, row):
                c.drawString(cx + 0.10 * inch, row_y - 0.12 * inch, cell)
        else:
            bg = BG_LIGHT if r_idx % 2 == 1 else WHITE
            c.setFillColor(bg)
            c.rect(0.65 * inch, row_y - rh + 0.18 * inch, PAGE_W - 1.3 * inch, rh, fill=1, stroke=0)
            c.setStrokeColor(LINE_GRAY)
            c.line(0.65 * inch, row_y - rh + 0.18 * inch, PAGE_W - 0.65 * inch, row_y - rh + 0.18 * inch)
            for c_idx, (cx, cw, cell) in enumerate(zip(col_x, col_w, row)):
                fname = "Helvetica-Bold" if c_idx == 0 else "Helvetica"
                draw_wrapped_text(c, cell, cx + 0.10 * inch, row_y - 0.08 * inch, cw - 0.16 * inch, fname, 10.8, 15, SLATE)
        row_y -= rh
    c.showPage()

    # Slide 4..7: Ulasan Masing-Masing Paper
    draw_paper_slide(
        c,
        4,
        total,
        "Artikel 1: Li dan Liu (2024)",
        "Soldering Defect Segmentation Method for PCB on Improved UNet",
        "Applied Sciences, 14(16), 7370 | DOI: 10.3390/app14167370",
        [
            ("Objek", "Cacat solder pada papan sirkuit cetak"),
            ("Citra", "Foto optik permukaan PCB (340 citra asli; 720 citra latih setelah augmentasi)"),
            ("Kegunaan Segmentasi", "Menandai lokasi dan batas area solder bermasalah langsung pada citra"),
            ("Acuan yang Digunakan", "Intensitas, tekstur, bentuk, dan kontur area solder"),
        ],
        [
            "Model menggunakan pengembangan U-Net dengan VGG16 sebagai encoder dan modul tambahan multiskala.",
            "Memakai Focal-Dice loss untuk mengatasi ketidakseimbangan piksel karena ukuran cacat jauh lebih kecil dibanding latar PCB.",
            "Hasil pengujian: mIoU 81,74%, mPA 87,33%, dan kecepatan sekitar 30,16 FPS.",
            "Dibandingkan langsung dengan U-Net standar, HRNet, dan DeepLabv3+.",
        ],
        "Jumlah citra asli (340 citra) masih relatif terbatas. Pengujian pada variasi jenis PCB, kamera, dan pencahayaan berbeda masih diperlukan sebelum diterapkan luas di lini produksi.",
    )

    draw_paper_slide(
        c,
        5,
        total,
        "Artikel 2: Kong dkk. (2024)",
        "Segmentation of void defects in X-ray images of chip solder joints based on PCB-DeepLabV3 algorithm",
        "Scientific Reports, 14, 11925 | DOI: 10.1038/s41598-024-61643-w",
        [
            ("Objek", "Rongga solder (void) di dalam sambungan solder chip LED"),
            ("Citra", "Citra sinar-X dari 450 chip LED (9 jenis chip), diolah menjadi 4.128 citra pelatihan"),
            ("Kegunaan Segmentasi", "Memisahkan area rongga tersembunyi untuk memeriksa letak dan luasnya"),
            ("Acuan yang Digunakan", "Tingkat keabuan sinar-X, tepi samar, dan bentuk rongga"),
        ],
        [
            "Berfokus pada cacat internal yang tidak tampak pada kamera optik biasa sehingga memerlukan pencitraan sinar-X.",
            "Mengusulkan PCB-DeepLabV3 dengan tulang punggung MobileNetV2 dan modul attention agar tepi rongga yang samar tetap tertangkap.",
            "Hasil pengujian: mIoU 81,69% dengan kecepatan inferensi 78,81 FPS pada perangkat pengujian peneliti.",
        ],
        "4.128 gambar berasal dari pemotongan dan penyaringan 450 chip LED. Generalisasi model pada jenis komponen selain chip LED atau mesin sinar-X lain masih perlu diuji.",
    )

    draw_paper_slide(
        c,
        6,
        total,
        "Artikel 3: Li dkk. (2024)",
        "Industry-Oriented Detection Method of PCBA Defects Using Semantic Segmentation Models",
        "IEEE/CAA Journal of Automatica Sinica, 11(6), 1438-1446 | DOI: 10.1109/JAS.2024.124422",
        [
            ("Objek", "Susunan komponen dan cacat pada PCBA (PCB yang sudah terpasang komponen)"),
            ("Citra", "Citra optik kamera CCD dari sistem inspeksi otomatis jalur produksi"),
            ("Kegunaan Segmentasi", "Memetakan komponen sebagai masukan pemeriksaan aturan geometris"),
            ("Acuan yang Digunakan", "Posisi, bentuk, dan susunan spasial komponen"),
        ],
        [
            "Menggabungkan segmentasi semantik berbasis jaringan saraf dengan aturan geometris tentang bentuk, posisi, dan relasi antarbagian.",
            "Pendekatan hibrid memanfaatkan tata letak komponen pabrik yang sudah diketahui, tidak bergantung sepenuhnya pada deep learning.",
            "Melaporkan peningkatan throughput inspeksi lebih dari 3 kali dibanding metode pembanding pada sistem uji.",
        ],
        "Metrik utama berupa throughput sistem inspeksi (bukan mIoU), sehingga angka kecepatan sangat terikat pada rancangan jalur produksi dan perangkat uji peneliti.",
    )

    draw_paper_slide(
        c,
        7,
        total,
        "Artikel 4: Guo dkk. (2025)",
        "CM-UNetv2: An Enhanced Semantic Segmentation Model for Precise PCB Defect Detection and Boundary Restoration",
        "Sensors, 25(16), 4919 | DOI: 10.3390/s25164919",
        [
            ("Objek", "Cacat permukaan PCB berukuran kecil dan tipis (jalur putus, tembaga berlebih)"),
            ("Citra", "Citra line-scan industri dataset MeiweiPCB (926 potongan, diubah ke 256x256 px)"),
            ("Kegunaan Segmentasi", "Menandai cacat kecil sekaligus menjaga ketepatan pemulihan batasnya"),
            ("Acuan yang Digunakan", "Tekstur permukaan, garis jalur tembaga, tepi, dan pola spasial"),
        ],
        [
            "Mengusulkan CM-UNetv2 yang memadukan fitur lokal dan konteks global melalui beberapa modul pemulihan batas.",
            "Pembagian data sekitar 80% untuk pelatihan dan 20% untuk pengujian.",
            "Hasil pengujian: mIoU 82,24%, F1-score 89,25%, precision 89,70%, recall 88,82%, kecepatan 47,32 FPS pada GPU RTX 4090.",
        ],
        "Angka mIoU tidak dapat langsung diklaim lebih unggul dibanding artikel lain karena dataset berbeda. Pengujian pada GPU RTX 4090 juga perlu dipertimbangkan untuk perangkat lebih sederhana.",
    )

    # Slide 8: Perbandingan Hasil
    draw_header_footer(
        c,
        "Perbandingan Hasil dan Catatan Kritis",
        "Mengapa angka metrik antar paper tidak dapat dibandingkan secara mentah",
        8,
        total,
    )
    comp_rows = [
        ("Penelitian", "Pendekatan", "Hasil yang Dilaporkan", "Catatan Konteks"),
        ("Li & Liu (2024)", "Improved U-Net (VGG16)", "mIoU 81,74%; mPA 87,33%; 30,16 FPS", "340 citra asli (optik)"),
        ("Kong dkk. (2024)", "PCB-DeepLabV3", "mIoU 81,69%; 78,81 FPS", "Citra sinar-X chip LED"),
        ("Li dkk. (2024)", "Segmentasi + aturan geometris", "Throughput > 3x pembanding", "Metrik kinerja sistem pabrik"),
        ("Guo dkk. (2025)", "CM-UNetv2", "mIoU 82,24%; F1 89,25%; 47,32 FPS", "FPS diukur di RTX 4090"),
    ]
    cx_list = [0.65 * inch, 2.75 * inch, 6.05 * inch, 9.75 * inch]
    ry = PAGE_H - 1.75 * inch
    for r_idx, row in enumerate(comp_rows):
        rh = 0.50 * inch if r_idx == 0 else 0.58 * inch
        if r_idx == 0:
            c.setFillColor(NAVY)
            c.rect(0.65 * inch, ry - rh + 0.18 * inch, PAGE_W - 1.3 * inch, rh, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 11)
        else:
            c.setFillColor(BG_LIGHT if r_idx % 2 == 1 else WHITE)
            c.rect(0.65 * inch, ry - rh + 0.18 * inch, PAGE_W - 1.3 * inch, rh, fill=1, stroke=0)
            c.setStrokeColor(LINE_GRAY)
            c.line(0.65 * inch, ry - rh + 0.18 * inch, PAGE_W - 0.65 * inch, ry - rh + 0.18 * inch)
            c.setFillColor(SLATE)
            c.setFont("Helvetica", 10.8)
        for cx, cell in zip(cx_list, row):
            c.drawString(cx + 0.10 * inch, ry - 0.12 * inch, cell)
        ry -= rh

    note_y = ry - 0.35 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.65 * inch, note_y, "Poin Perbandingan Utama:")
    note_y -= 0.28 * inch
    for line in [
        "1. Perbandingan adil mensyaratkan dataset, pembagian data, dan perangkat keras uji yang sama.",
        "2. Tantangan bersama keempat studi adalah ketelitian pada cacat berukuran sangat kecil atau berbatas tipis.",
        "3. Penambahan modul attention atau multiskala membantu detail tepi, tetapi perlu diseimbangkan dengan kecepatan inferensi nyata.",
    ]:
        note_y = draw_wrapped_text(c, line, 0.75 * inch, note_y, PAGE_W - 1.5 * inch, font_size=11.8, leading=17.5)
        note_y -= 4
    c.showPage()

    # Slide 9: Kesimpulan dan Daftar Pustaka
    draw_header_footer(
        c,
        "Kesimpulan dan Daftar Pustaka",
        "Rangkuman temuan serta daftar rujukan artikel terindeks Scopus (2024-2025)",
        9,
        total,
    )
    y = PAGE_H - 1.65 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.65 * inch, y, "Kesimpulan:")
    y -= 0.28 * inch
    for point in [
        "- Segmentasi citra membantu inspeksi PCB dengan menunjukkan lokasi, bentuk, dan batas cacat sampai tingkat piksel.",
        "- Pilihan citra dan arsitektur bergantung pada target inspeksi: kamera optik/line-scan untuk permukaan, sinar-X untuk rongga internal, dan kombinasi aturan geometris untuk efisiensi lini produksi.",
        "- Untuk eksperimen lanjutan, pengujian sebaiknya dimulai dari dataset PCB terbuka dengan U-Net dasar sebagai pembanding pada perangkat yang sama.",
    ]:
        y = draw_wrapped_text(c, point, 0.75 * inch, y, PAGE_W - 1.45 * inch, font_size=11.5, leading=16.5)
        y -= 4

    y -= 0.20 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.65 * inch, y, "Daftar Pustaka:")
    y -= 0.28 * inch
    refs = [
        "1. Li, Z., & Liu, X. (2024). Soldering Defect Segmentation Method for PCB on Improved UNet. Applied Sciences, 14(16), 7370. https://doi.org/10.3390/app14167370",
        "2. Kong, D., Hu, X., Gong, Z., & Zhang, D. (2024). Segmentation of void defects in X-ray images of chip solder joints based on PCB-DeepLabV3 algorithm. Scientific Reports, 14, 11925. https://doi.org/10.1038/s41598-024-61643-w",
        "3. Li, Y., et al. (2024). Industry-Oriented Detection Method of PCBA Defects Using Semantic Segmentation Models. IEEE/CAA Journal of Automatica Sinica, 11(6), 1438-1446. https://doi.org/10.1109/JAS.2024.124422",
        "4. Guo, Q., Chen, Y., Zhu, Y., & Chen, D. (2025). CM-UNetv2: An Enhanced Semantic Segmentation Model for Precise PCB Defect Detection and Boundary Restoration. Sensors, 25(16), 4919. https://doi.org/10.3390/s25164919",
    ]
    for ref in refs:
        y = draw_wrapped_text(c, ref, 0.75 * inch, y, PAGE_W - 1.45 * inch, font_size=10.3, leading=14.5, color=SLATE)
        y -= 4

    c.showPage()
    c.save()
    print(f"Slide presentasi Tugas 4 berhasil dibuat: {PDF_PATH}")


if __name__ == "__main__":
    build_slides()
