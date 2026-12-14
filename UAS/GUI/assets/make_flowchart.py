import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch

def draw_box(ax, x, y, w, h, text, fc="#F8FAFC", ec="#1E3A5F", lw=1.6, fontsize=9.3, fontweight="normal", text_color="#0F172A"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=4
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, fontweight=fontweight, color=text_color,
            linespacing=1.22, zorder=5)

def draw_parallelogram(ax, x, y, w, h, text, fc="#EBF4FA", ec="#1E3A5F", lw=1.6, fontsize=9.3, skew=0.16):
    pts = [
        (x + skew, y + h),
        (x + w, y + h),
        (x + w - skew, y),
        (x, y),
    ]
    poly = Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=4)
    ax.add_patch(poly)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, color="#0F172A", linespacing=1.22, zorder=5)

def draw_arrow(ax, x1, y1, x2, y2, color="#334155", lw=1.45, ls="-"):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        color=color, linewidth=lw, linestyle=ls, zorder=3
    )
    ax.add_patch(arr)

def draw_polyline_arrow(ax, pts, color="#334155", lw=1.45, ls="-"):
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    if len(pts) > 2:
        ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, zorder=3)
    draw_arrow(ax, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], color=color, lw=lw, ls=ls)

def draw_group(ax, x, y, w, h, title, fc="#F8FAFC", ec="#94A3B8"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        facecolor=fc, edgecolor=ec, linewidth=1.3, linestyle="--", zorder=1
    )
    ax.add_patch(box)
    ax.text(x + 0.18, y + h - 0.11, title, ha="left", va="top",
            fontsize=9.0, fontweight="bold", color="#1E3A5F",
            bbox=dict(boxstyle="round,pad=0.18", facecolor=fc, edgecolor="none", alpha=0.95),
            zorder=6)

def main():
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(11.2, 13.8), dpi=450)
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 13.8)
    ax.axis("off")

    # Stage 1: Input & Standardisasi
    draw_group(ax, 0.35, 10.85, 10.25, 2.55, "TAHAP 1: AKUISISI DATA, STANDARDISASI, DAN PEMBAGIAN SUBSET", fc="#F8FAFC", ec="#64748B")
    draw_parallelogram(ax, 0.65, 12.02, 3.65, 0.82, "Citra Udara RGB Asli\n(290 berkas .jpg)")
    draw_parallelogram(ax, 6.65, 12.02, 3.65, 0.82, "Ground-Truth Mask\n(290 berkas .png)")
    draw_box(ax, 0.65, 11.02, 3.65, 0.72, "Resize 512 x 512 piksel\n(Interpolasi Bilinear)")
    draw_box(ax, 6.65, 11.02, 3.65, 0.72, "Resize 512 x 512 (Nearest)\n+ Binerisasi Ambang >= 128")
    draw_box(ax, 4.62, 11.02, 1.72, 1.82, "Pembagian\nTerstratifikasi\n\nKalibrasi 20%\n(58 citra)\nUji 80%\n(232 citra)", fc="#FEF9E7", ec="#B7791F", fontsize=8.4)

    draw_arrow(ax, 2.47, 12.02, 2.47, 11.74)
    draw_arrow(ax, 8.47, 12.02, 8.47, 11.74)
    draw_arrow(ax, 4.30, 11.38, 4.62, 11.38)
    draw_arrow(ax, 6.65, 11.38, 6.34, 11.38)

    # Stage 2: Prapemrosesan
    draw_group(ax, 0.35, 8.20, 6.80, 2.25, "TAHAP 2: PRAPEMROSESAN CITRA", fc="#F0F9FF", ec="#0284C7")
    draw_box(ax, 0.65, 9.30, 2.75, 0.72, "Median Filter\n(Kernel 5 x 5)")
    draw_box(ax, 3.95, 9.30, 2.95, 0.72, "Konversi Ruang Warna\nRGB ke CIE L*a*b*")
    draw_box(ax, 3.95, 8.35, 2.95, 0.70, "CLAHE pada Kanal L*\n(clipLimit=2.0, grid 8x8)")
    draw_box(ax, 0.65, 8.35, 2.75, 0.70, "Rekonstruksi Citra\nL*_CLAHE, a*, b*")

    draw_arrow(ax, 2.02, 11.02, 2.02, 10.02)
    draw_arrow(ax, 3.40, 9.66, 3.95, 9.66)
    draw_arrow(ax, 5.42, 9.30, 5.42, 9.05)
    draw_arrow(ax, 3.95, 8.70, 3.40, 8.70)

    # Evaluasi FR box on right
    draw_box(ax, 7.70, 8.50, 2.90, 1.45, "Evaluasi Full-Reference\n(Citra Asli vs Praproses)\n\nMSE, PSNR, dan SSIM", fc="#FDF2F2", ec="#B91C1C", fontweight="bold", fontsize=8.9)
    # Clean dashed routes to FR
    draw_polyline_arrow(ax, [(3.75, 11.02), (3.75, 10.62), (9.15, 10.62), (9.15, 9.95)], color="#64748B", lw=1.35, ls="--")
    draw_polyline_arrow(ax, [(2.80, 8.35), (2.80, 8.05), (7.45, 8.05), (7.45, 9.22), (7.70, 9.22)], color="#64748B", lw=1.35, ls="--")

    # Stage 3: Segmentasi & Baseline/Ablation
    draw_group(ax, 0.35, 4.75, 6.80, 3.05, "TAHAP 3: SEGMENTASI CITRA (USULAN, ABLATION, & BASELINE)", fc="#F0FDF4", ec="#15803D")
    draw_box(ax, 0.65, 6.68, 2.95, 0.72, "Pembentukan Vektor Fitur\n(262.144 x D piksel)")
    draw_box(ax, 4.00, 6.68, 2.90, 0.72, "K-Means Clustering\n(K=2 / K=3, k-means++)")
    draw_box(ax, 4.00, 5.75, 2.90, 0.70, "Seleksi Klaster Air Otomatis\n(Profil Kalibrasi 20%)")
    draw_box(ax, 0.65, 5.75, 2.95, 0.70, "Operasi Morfologi\nClosing 7x7 & Opening 5x5")
    draw_box(ax, 0.65, 4.92, 6.25, 0.60, "Skenario Pembanding: Otsu Grayscale | K-Means RGB | K-Means a*b* | Lab* Tanpa CLAHE", fc="#ECFDF5", ec="#047857", fontsize=8.4)

    draw_arrow(ax, 2.02, 8.35, 2.02, 7.40)
    draw_arrow(ax, 3.60, 7.04, 4.00, 7.04)
    draw_arrow(ax, 5.45, 6.68, 5.45, 6.45)
    draw_arrow(ax, 4.00, 6.10, 3.60, 6.10)

    # Dotted route from Kalibrasi 20% to Seleksi Klaster Air Otomatis
    draw_polyline_arrow(ax, [(5.48, 11.02), (5.48, 10.72), (7.30, 10.72), (7.30, 6.10), (6.90, 6.10)], color="#B7791F", lw=1.4, ls=":")

    # Binary Mask Output & Confusion Matrix Evaluation on right
    draw_parallelogram(ax, 7.70, 6.22, 2.90, 0.85, "Binary Mask Prediksi\n(Putih=Air, Hitam=Daratan)", fc="#EBF4FA", ec="#1E3A5F", fontsize=8.8)
    draw_box(ax, 7.70, 4.45, 2.90, 1.38, "Evaluasi Segmentasi\n(Confusion Matrix Piksel)\n\nAccuracy, Precision, Recall,\nF1-Score, IoU, & MAE Luas", fc="#FDF2F2", ec="#B91C1C", fontweight="bold", fontsize=8.6)

    # Route from Morfologi -> Binary Mask Prediksi (below Morfologi, above pembanding)
    draw_polyline_arrow(ax, [(2.12, 5.75), (2.12, 5.62), (7.48, 5.62), (7.48, 6.64), (7.70, 6.64)], color="#334155", lw=1.45)
    # Binary Mask Prediksi -> Confusion Matrix
    draw_arrow(ax, 9.15, 6.22, 9.15, 5.83)

    # Ground-Truth Mask -> Confusion Matrix (right outer track)
    draw_polyline_arrow(ax, [(10.30, 11.38), (10.95, 11.38), (10.95, 5.14), (10.60, 5.14)], color="#1E3A5F", lw=1.55)
    ax.text(11.12, 8.25, "Ground-Truth Mask Biner (512 x 512)", rotation=270, ha="center", va="center", fontsize=8.6, color="#1E3A5F")

    # Stage 4: ROI & Ekstraksi Fitur
    draw_group(ax, 0.35, 2.15, 6.80, 2.25, "TAHAP 4: ISOLASI ROI DAN EKSTRAKSI FITUR", fc="#FFF7ED", ec="#C2410C")
    draw_box(ax, 0.65, 3.25, 2.95, 0.72, "Isolasi Area Genangan\n(ROI Masking pada Grayscale)")
    draw_box(ax, 4.00, 3.25, 2.90, 0.72, "Masked GLCM (d=1;\n0, 45, 90, 135 derajat)")
    draw_box(ax, 4.00, 2.30, 2.90, 0.72, "Fitur Tekstur Air:\nContrast, Correlation,\nEnergy, Homogeneity", fontsize=8.7)
    draw_box(ax, 0.65, 2.30, 2.95, 0.72, "Fitur Geometris:\nFlood Coverage Ratio (%)")

    # Binary Mask Prediksi -> Stage 4 (clean channel between Stage 3 and Stage 4)
    draw_polyline_arrow(ax, [(7.70, 6.45), (7.42, 6.45), (7.42, 4.56), (2.12, 4.56), (2.12, 3.97)], color="#334155", lw=1.45)
    draw_arrow(ax, 3.60, 3.61, 4.00, 3.61)
    draw_arrow(ax, 5.45, 3.25, 5.45, 3.02)
    draw_arrow(ax, 2.12, 3.25, 2.12, 3.02)

    # Stage 5: Output Akhir
    draw_group(ax, 0.35, 0.25, 10.25, 1.55, "TAHAP 5: PENYAJIAN OUTPUT DAN ANALISIS HASIL", fc="#F8FAFC", ec="#1E3A5F")
    draw_parallelogram(ax, 0.65, 0.48, 4.45, 0.90, "Visualisasi Before-After, Binary Mask,\ndan Overlay Kontur Genangan Banjir", fc="#EBF4FA", ec="#1E3A5F", fontsize=9.0)
    draw_parallelogram(ax, 5.65, 0.48, 4.65, 0.90, "Tabel Rekapitulasi Fitur GLCM, Rasio Luas (%),\nPerbandingan Ablation, serta Metrik FR & CM", fc="#EBF4FA", ec="#1E3A5F", fontsize=9.0)

    draw_arrow(ax, 2.12, 2.30, 2.12, 1.38)
    draw_polyline_arrow(ax, [(5.45, 2.30), (5.45, 1.98), (7.20, 1.98), (7.20, 1.38)], color="#334155", lw=1.45)
    draw_arrow(ax, 9.15, 4.45, 9.15, 1.38)
    # Evaluasi FR -> Output (dashed route along x=10.75)
    draw_polyline_arrow(ax, [(10.60, 9.22), (10.75, 9.22), (10.75, 1.98), (9.90, 1.98), (9.90, 1.38)], color="#B91C1C", lw=1.25, ls="--")

    plt.tight_layout(pad=0.25)
    out_path = r"F:\Coolyeah\Semester 7\PCD\UAS\assets\flowchart_metodologi.png"
    plt.savefig(out_path, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Regenerated clean flowchart:", out_path)

if __name__ == "__main__":
    main()
