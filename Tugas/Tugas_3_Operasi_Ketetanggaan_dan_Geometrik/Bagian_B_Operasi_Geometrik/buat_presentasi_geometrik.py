"""Generator slide presentasi PDF (16:9) untuk Tugas 3 Bagian B: Operasi Geometrik.

Nama : Naufal Elyzar
NIM  : 2310817210019
"""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
PDF_PATH = BASE_DIR / "Presentasi_Operasi_Geometrik_Naufal_Elyzar.pdf"

PAGE_W, PAGE_H = 13.333 * inch, 7.5 * inch

NAVY = colors.HexColor("#1B2A4A")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
ACCENT = colors.HexColor("#B45309")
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
    font_size: float = 13,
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


def draw_header_footer(c: canvas.Canvas, title: str, subtitle: str, slide_num: int, total_slides: int) -> None:
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    c.setFillColor(NAVY)
    c.rect(0, PAGE_H - 1.15 * inch, PAGE_W, 1.15 * inch, fill=1, stroke=0)

    c.setFillColor(ACCENT)
    c.rect(0, PAGE_H - 1.20 * inch, PAGE_W, 0.05 * inch, fill=1, stroke=0)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(0.65 * inch, PAGE_H - 0.62 * inch, title)

    c.setFont("Helvetica", 11.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.65 * inch, PAGE_H - 0.94 * inch, subtitle)

    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(0.75)
    c.line(0.65 * inch, 0.55 * inch, PAGE_W - 0.65 * inch, 0.55 * inch)

    c.setFont("Helvetica", 9.5)
    c.setFillColor(MUTED)
    c.drawString(0.65 * inch, 0.30 * inch, "Pengolahan Citra Digital | Tugas 3 Bagian B (Mandiri) | Naufal Elyzar (2310817210019)")
    c.drawRightString(PAGE_W - 0.65 * inch, 0.30 * inch, f"{slide_num} / {total_slides}")


def draw_image_fit(c: canvas.Canvas, img_path: Path, x: float, y: float, max_w: float, max_h: float) -> None:
    reader = ImageReader(str(img_path))
    iw, ih = reader.getSize()
    scale = min(max_w / iw, max_h / ih)
    dw, dh = iw * scale, ih * scale
    ox = x + (max_w - dw) / 2.0
    oy = y + (max_h - dh) / 2.0
    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(0.8)
    c.rect(ox - 2, oy - 2, dw + 4, dh + 4, fill=0, stroke=1)
    c.drawImage(reader, ox, oy, width=dw, height=dh)


def build_slides() -> None:
    topics = [
        (
            "1. Menggeser Citra (Translasi)",
            "Memindahkan posisi seluruh piksel secara mendatar dan vertikal",
            "Translasi menggeser posisi setiap piksel sejauh sx pada sumbu horizontal dan sy pada sumbu vertikal tanpa mengubah ukuran maupun orientasi objek.",
            [
                "Rumus maju: x' = x + sx dan y' = y + sy.",
                "Pemetaan balik: untuk setiap piksel tujuan (x', y'), ambil intensitas asal pada x = x' - sx dan y = y' - sy.",
                "Piksel yang koordinat asalnya berada di luar batas citra diisi nilai 0 (hitam).",
            ],
            OUTPUT_DIR / "01_menggeser_citra.png",
        ),
        (
            "2. Memutar Citra terhadap Pusat (0, 0)",
            "Rotasi sudut theta dengan poros pojok kiri-atas citra",
            "Rotasi memutar koordinat piksel sebesar sudut theta searah atau berlawanan jarum jam terhadap titik asal (0, 0) di pojok kiri-atas.",
            [
                "Pemetaan balik: x = x' cos(theta) + y' sin(theta), y = -x' sin(theta) + y' cos(theta).",
                "Karena poros berada di pojok kiri-atas, sebagian area citra bergeser keluar dari kanvas awal dan terpotong.",
                "Hasil posisi koordinat pecahan dibulatkan ke piksel terdekat agar dapat dibaca dari matriks asal.",
            ],
            OUTPUT_DIR / "02_memutar_citra_origin.png",
        ),
        (
            "3. Interpolasi Piksel (Nearest Neighbor)",
            "Pembulatan koordinat pecahan menggunakan round() dan floor()",
            "Transformasi geometrik menghasilkan koordinat sumber berupa bilangan pecahan. Interpolasi piksel menentukan nilai intensitas yang diambil pada posisi pecahan tersebut.",
            [
                "Metode tetangga terdekat memilih satu piksel asal menggunakan pembulatan round() atau pembulatan ke bawah floor().",
                "Kelebihan: komputasi sangat cepat dan tidak menciptakan warna baru di luar nilai asli.",
                "Kelemahan: menimbulkan tepi bergerigi (aliasing) pada garis miring saat rotasi atau perbesaran.",
            ],
            OUTPUT_DIR / "03_interpolasi_piksel.png",
        ),
        (
            "4. Bilinear Interpolation",
            "Resampling berbobot jarak dari empat piksel tetangga terdekat",
            "Interpolasi bilinear memperkirakan intensitas baru menggunakan rata-rata berbobot dari empat piksel asal di sekitar koordinat pecahan (x, y).",
            [
                "Tentukan empat sudut integer: (x0, y0), (x1, y0), (x0, y1), dan (x1, y1), dengan fraksi dx = x - x0 dan dy = y - y0.",
                "Hitung interpolasi horizontal pada baris atas dan bawah, lalu gabungkan secara vertikal dengan bobot (1 - dy) dan dy.",
                "Hasil tepi miring jauh lebih halus dibanding nearest neighbor; selisih terbesar muncul tepat di sepanjang batas objek.",
            ],
            OUTPUT_DIR / "04_bilinear_interpolation.png",
        ),
        (
            "5. Pemutaran Citra pada Sebarang Koordinat",
            "Memindahkan poros rotasi ke titik (xc, yc) pilihan pengguna",
            "Agar objek tidak terlempar keluar bingkai seperti pada rotasi terhadap (0, 0), poros putaran dipindahkan ke titik pusat sebarang (xc, yc), misalnya tengah citra.",
            [
                "Langkah 1: geser koordinat tujuan relatif terhadap poros (dx = x' - xc, dy = y' - yc).",
                "Langkah 2: terapkan matriks rotasi balik pada (dx, dy) sebesar sudut theta.",
                "Langkah 3: kembalikan koordinat ke sistem semula dengan menambahkan (xc, yc) lalu lakukan interpolasi bilinear.",
            ],
            OUTPUT_DIR / "05_rotasi_sebarang_koordinat.png",
        ),
        (
            "6. Memutar Citra Secara Utuh",
            "Menghitung ulang dimensi kanvas agar tidak ada sudut terpotong",
            "Rotasi pada kanvas berukuran tetap selalu memotong sudut citra. Rotasi utuh memperluas kanvas mengikuti rentang minimum dan maksimum keempat sudut setelah diputar.",
            [
                "Transformasikan empat titik sudut (0,0), (W-1,0), (0,H-1), dan (W-1,H-1) dengan sudut theta.",
                "Hitung lebar baru W' = ceil(max_x - min_x) + 1 dan tinggi baru H' = ceil(max_y - min_y) + 1.",
                "Pada citra uji 400 x 600 dengan rotasi 35 derajat, kanvas otomatis melebar menjadi 672 x 721 piksel tanpa kehilangan informasi.",
            ],
            OUTPUT_DIR / "06_memutar_citra_utuh.png",
        ),
        (
            "7. Memperbesar Citra (Zooming)",
            "Penskalaan seragam dengan faktor skala s > 1",
            "Perbesaran citra menambah jumlah piksel pada sumbu lebar dan tinggi secara proporsional sehingga detail area tertentu dapat diamati lebih besar.",
            [
                "Dimensi keluaran dihitung sebagai H' = round(H * sy) dan W' = round(W * sx) dengan sx = sy = 2.5.",
                "Setiap koordinat tujuan (x', y') dipetakan balik ke sumber melalui x = x' / sx dan y = y' / sy.",
                "Nearest neighbor menghasilkan tampilan kotak-kotak (blok), sedangkan bilinear menghasilkan transisi gradasi lebih mulus.",
            ],
            OUTPUT_DIR / "07_memperbesar_citra.png",
        ),
        (
            "8. Skala Vertikal < Horizontal",
            "Penskalaan non-seragam (anisotropik) dengan sy < sx",
            "Operasi penskalaan tidak harus menggunakan faktor yang sama pada kedua sumbu. Ketika sy < sx, citra menyusut secara vertikal sambil melebar secara horizontal.",
            [
                "Gunakan dua faktor berbeda: sy = 0.65 (vertikal menyusut) dan sx = 1.50 (horizontal melebar).",
                "Citra asli 400 x 600 berubah dimensi menjadi 260 x 900 piksel.",
                "Pemetaan balik dilakukan terpisah per sumbu (y = y' / sy, x = x' / sx) dengan resampling bilinear.",
            ],
            OUTPUT_DIR / "08_skala_vertikal_kurang_horizontal.png",
        ),
        (
            "9. Pencerminan Citra (Mirroring / Flipping)",
            "Menukar posisi piksel secara simetris pada sumbu horizontal atau vertikal",
            "Pencerminan membalik orientasi citra seperti bayangan cermin dengan menukar piksel yang saling berseberangan tanpa mengubah nilai intensitasnya.",
            [
                "Pencerminan horizontal (kiri-kanan): g(y, x) = f(y, W - 1 - x).",
                "Pencerminan vertikal (atas-bawah): g(y, x) = f(H - 1 - y, x).",
                "Kombinasi keduanya sekaligus ekuivalen dengan rotasi 180 derajat dan tidak membutuhkan interpolasi karena koordinat selalu bilangan bulat.",
            ],
            OUTPUT_DIR / "09_pencerminan_citra.png",
        ),
    ]

    total_slides = 2 + len(topics) + 1
    c = canvas.Canvas(str(PDF_PATH), pagesize=(PAGE_W, PAGE_H))

    # Slide 1: Sampul
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.rect(0.85 * inch, 4.95 * inch, 1.35 * inch, 0.08 * inch, fill=1, stroke=0)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 34)
    c.drawString(0.85 * inch, 4.25 * inch, "Operasi Geometrik pada Citra Digital")
    c.setFont("Helvetica", 18)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, 3.72 * inch, "Definisi, Cara Kerja Matematis, dan Implementasi Python (Dari Nol)")

    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(WHITE)
    c.drawString(0.85 * inch, 2.35 * inch, "Disusun oleh: Naufal Elyzar")
    c.setFont("Helvetica", 12.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, 2.03 * inch, "NIM: 2310817210019  |  Pengerjaan Mandiri")
    c.drawString(0.85 * inch, 1.71 * inch, "Mata Kuliah: Pengolahan Citra Digital (Tugas 3 Bagian B)")
    c.showPage()

    # Slide 2: Konsep Umum
    draw_header_footer(
        c,
        "Konsep Dasar Operasi Geometrik",
        "Perbedaan operasi piksel biasa dengan transformasi koordinat spasial",
        2,
        total_slides,
    )
    y = PAGE_H - 1.75 * inch
    y = draw_wrapped_text(
        c,
        "Operasi geometrik memodifikasi hubungan spasial antar piksel (posisi, ukuran, atau orientasi citra) melalui fungsi pemetaan koordinat (x', y') = T(x, y).",
        0.65 * inch,
        y,
        PAGE_W - 1.3 * inch,
        font_name="Helvetica",
        font_size=14,
        leading=21,
    )

    boxes = [
        (
            "1. Pemetaan Balik (Inverse Mapping)",
            "Alih-alih mengirim piksel asal ke tujuan yang rawan menyisakan lubang kosong, setiap piksel tujuan (x', y') ditelusuri balik ke koordinat sumbernya (x, y) = T^-1(x', y').",
        ),
        (
            "2. Kebutuhan Interpolasi",
            "Koordinat balik (x, y) sering berupa bilangan pecahan (misal 124.37). Nilai intensitas harus diestimasi melalui Nearest Neighbor (round/floor) atau Bilinear Interpolation.",
        ),
        (
            "3. Pengelolaan Batas & Kanvas",
            "Koordinat sumber di luar batas citra diisi 0 (hitam). Pada rotasi utuh atau penskalaan, dimensi kanvas keluaran dihitung ulang agar seluruh citra tetap termuat.",
        ),
    ]
    box_w = (PAGE_W - 1.9 * inch) / 3.0
    box_y = 1.45 * inch
    box_h = 3.25 * inch
    for idx, (b_title, b_body) in enumerate(boxes):
        bx = 0.65 * inch + idx * (box_w + 0.3 * inch)
        c.setFillColor(BG_LIGHT)
        c.setStrokeColor(LINE_GRAY)
        c.setLineWidth(1)
        c.roundRect(bx, box_y, box_w, box_h, 6, fill=1, stroke=1)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 13.5)
        c.drawString(bx + 0.22 * inch, box_y + box_h - 0.45 * inch, b_title)
        draw_wrapped_text(
            c,
            b_body,
            bx + 0.22 * inch,
            box_y + box_h - 0.85 * inch,
            box_w - 0.44 * inch,
            font_name="Helvetica",
            font_size=12,
            leading=18,
            color=SLATE,
        )
    c.showPage()

    # Slide 3..11: Sembilan Operasi Geometrik
    for idx, (title, subtitle, definisi, steps, img_path) in enumerate(topics, start=3):
        draw_header_footer(c, title, subtitle, idx, total_slides)

        top_y = PAGE_H - 1.55 * inch
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 12.5)
        c.drawString(0.65 * inch, top_y, "Definisi:")
        y_after_def = draw_wrapped_text(
            c,
            definisi,
            0.65 * inch,
            top_y - 0.24 * inch,
            PAGE_W - 1.3 * inch,
            font_name="Helvetica",
            font_size=11.5,
            leading=16,
        )

        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 12.5)
        c.drawString(0.65 * inch, y_after_def - 0.08 * inch, "Cara Kerja:")
        cur_y = y_after_def - 0.30 * inch
        for bullet in steps:
            c.setFillColor(ACCENT)
            c.drawString(0.75 * inch, cur_y, "-")
            cur_y = draw_wrapped_text(
                c,
                bullet,
                0.95 * inch,
                cur_y,
                PAGE_W - 1.6 * inch,
                font_name="Helvetica",
                font_size=11.0,
                leading=15,
            )
            cur_y -= 2

        img_top = cur_y - 0.10 * inch
        img_bottom = 0.72 * inch
        draw_image_fit(c, img_path, 0.65 * inch, img_bottom, PAGE_W - 1.3 * inch, max(1.5 * inch, img_top - img_bottom))
        c.showPage()

    # Slide 12: Ringkasan
    draw_header_footer(
        c,
        "Ringkasan 9 Operasi Geometrik",
        "Perbandingan jenis transformasi, interpolasi, dan perubahan dimensi keluaran",
        total_slides,
        total_slides,
    )
    rows = [
        ("Operasi", "Pemetaan Koordinat Utama", "Interpolasi", "Dimensi Keluaran"),
        ("1. Menggeser citra", "x = x' - sx, y = y' - sy", "Tidak (integer)", "Tetap (400 x 600)"),
        ("2. Memutar pusat (0,0)", "Rotasi balik poros (0, 0)", "round / floor", "Tetap (sebagian terpotong)"),
        ("3. Interpolasi piksel", "round() atau floor()", "Nearest neighbor", "Tetap (tepi bergerigi)"),
        ("4. Bilinear interpolation", "Bobot 4 tetangga terdekat", "Bilinear", "Tetap (tepi halus)"),
        ("5. Rotasi sebarang titik", "Geser ke (xc, yc), putar, kembalikan", "Bilinear", "Tetap (sudut terpotong)"),
        ("6. Memutar secara utuh", "Bounding box dari 4 sudut citra", "Bilinear", "Berubah (672 x 721 pada 35 deg)"),
        ("7. Memperbesar citra", "x = x' / s, y = y' / s (s > 1)", "Nearest / Bilinear", "Membesar (2.5x)"),
        ("8. Skala vertikal < horizontal", "x = x' / sx, y = y' / sy (sy < sx)", "Bilinear", "Berubah (260 x 900)"),
        ("9. Pencerminan citra", "x' = W-1-x atau y' = H-1-y", "Tidak (integer)", "Tetap (400 x 600)"),
    ]
    col_x = [0.65 * inch, 3.65 * inch, 7.65 * inch, 9.75 * inch]
    row_h = 0.48 * inch
    start_y = PAGE_H - 1.65 * inch
    for r_idx, row in enumerate(rows):
        ry = start_y - r_idx * row_h
        if r_idx == 0:
            c.setFillColor(NAVY)
            c.rect(0.65 * inch, ry - 0.12 * inch, PAGE_W - 1.3 * inch, row_h, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 11)
        else:
            bg = BG_LIGHT if r_idx % 2 == 1 else WHITE
            c.setFillColor(bg)
            c.rect(0.65 * inch, ry - 0.12 * inch, PAGE_W - 1.3 * inch, row_h, fill=1, stroke=0)
            c.setStrokeColor(LINE_GRAY)
            c.setLineWidth(0.5)
            c.line(0.65 * inch, ry - 0.12 * inch, PAGE_W - 0.65 * inch, ry - 0.12 * inch)
            c.setFillColor(SLATE)
            c.setFont("Helvetica", 10.5)
        for cx, cell in zip(col_x, row):
            c.drawString(cx + 0.10 * inch, ry + 0.05 * inch, cell)

    c.showPage()
    c.save()
    print(f"Slide presentasi berhasil dibuat: {PDF_PATH}")


if __name__ == "__main__":
    build_slides()
