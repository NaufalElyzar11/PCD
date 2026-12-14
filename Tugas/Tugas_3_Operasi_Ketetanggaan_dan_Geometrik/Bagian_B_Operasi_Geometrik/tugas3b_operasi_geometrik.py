"""Tugas 3 Bagian B Pengolahan Citra Digital: Operasi Geometrik Citra.

Nama  : Naufal Elyzar
NIM   : 2310817210019
Mode  : Mandiri

Mengimplementasikan sembilan operasi geometrik dari nol (tanpa cv2.warpAffine)
sesuai kolom kanan slide Tugas PCD 3 dan materi PCD 4:
1. Menggeser citra (Translasi)
2. Memutar citra (Rotasi pusat (0, 0))
3. Interpolasi piksel (Nearest-Neighbor: round vs floor)
4. Bilinear interpolation
5. Pemutaran citra sebarang koordinat
6. Memutar citra secara utuh (tanpa terpotong)
7. Memperbesar citra
8. Skala vertikal < horizontal
9. Pencerminan citra (horizontal, vertikal, dan gabungan)
"""

from pathlib import Path
import cv2
import matplotlib.pyplot as plt
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "citra_input.jpg"
OUTPUT_DIR = BASE_DIR / "output"


def load_rgb(path: Path) -> np.ndarray:
    bgr = cv2.imread(str(path))
    if bgr is None:
        raise FileNotFoundError(f"Citra tidak ditemukan: {path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def sample_nearest(img: np.ndarray, src_y: np.ndarray, src_x: np.ndarray, mode: str = "round") -> np.ndarray:
    h, w, ch = img.shape
    if mode == "floor":
        iy = np.floor(src_y).astype(np.int64)
        ix = np.floor(src_x).astype(np.int64)
    else:
        iy = np.round(src_y).astype(np.int64)
        ix = np.round(src_x).astype(np.int64)

    valid = (iy >= 0) & (iy < h) & (ix >= 0) & (ix < w)
    out = np.zeros(src_y.shape + (ch,), dtype=np.uint8)
    out[valid] = img[iy[valid], ix[valid]]
    return out


def sample_bilinear(img: np.ndarray, src_y: np.ndarray, src_x: np.ndarray) -> np.ndarray:
    h, w, ch = img.shape
    y0 = np.floor(src_y).astype(np.int64)
    x0 = np.floor(src_x).astype(np.int64)
    y1 = y0 + 1
    x1 = x0 + 1

    valid = (y0 >= 0) & (y1 < h) & (x0 >= 0) & (x1 < w)
    out = np.zeros(src_y.shape + (ch,), dtype=np.uint8)
    if not np.any(valid):
        return out

    yv0, xv0 = y0[valid], x0[valid]
    yv1, xv1 = y1[valid], x1[valid]
    dy = (src_y[valid] - yv0)[:, None]
    dx = (src_x[valid] - xv0)[:, None]

    # Rata-rata berbobot empat piksel tetangga terdekat berdasarkan jarak fraksional.
    p00 = img[yv0, xv0].astype(np.float64)
    p01 = img[yv0, xv1].astype(np.float64)
    p10 = img[yv1, xv0].astype(np.float64)
    p11 = img[yv1, xv1].astype(np.float64)

    top = (1.0 - dx) * p00 + dx * p01
    bottom = (1.0 - dx) * p10 + dx * p11
    val = (1.0 - dy) * top + dy * bottom
    out[valid] = np.clip(np.round(val), 0, 255).astype(np.uint8)
    return out


def translate_image(img: np.ndarray, sx: int, sy: int) -> np.ndarray:
    h, w = img.shape[:2]
    yy, xx = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    return sample_nearest(img, yy - sy, xx - sx, mode="round")


def rotate_image(
    img: np.ndarray,
    angle_deg: float,
    center: tuple[float, float] = (0.0, 0.0),
    interp: str = "bilinear",
    keep_full: bool = False,
) -> np.ndarray:
    h, w = img.shape[:2]
    rad = np.deg2rad(angle_deg)
    cosa, sina = np.cos(rad), np.sin(rad)
    cx, cy = center

    if keep_full:
        corners_x = np.array([0, w - 1, 0, w - 1], dtype=np.float64) - cx
        corners_y = np.array([0, 0, h - 1, h - 1], dtype=np.float64) - cy
        rot_x = corners_x * cosa - corners_y * sina
        rot_y = corners_x * sina + corners_y * cosa
        min_x, max_x = rot_x.min(), rot_x.max()
        min_y, max_y = rot_y.min(), rot_y.max()
        out_w = int(np.ceil(max_x - min_x)) + 1
        out_h = int(np.ceil(max_y - min_y)) + 1
        yy, xx = np.meshgrid(np.arange(out_h), np.arange(out_w), indexing="ij")
        dx = xx + min_x
        dy = yy + min_y
    else:
        yy, xx = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
        dx = xx - cx
        dy = yy - cy

    # Pemetaan balik (inverse mapping) mencegah munculnya lubang piksel pada hasil rotasi.
    src_x = dx * cosa + dy * sina + cx
    src_y = -dx * sina + dy * cosa + cy

    if interp == "bilinear":
        return sample_bilinear(img, src_y, src_x)
    return sample_nearest(img, src_y, src_x, mode=interp)


def scale_image(img: np.ndarray, sx: float, sy: float, interp: str = "bilinear") -> np.ndarray:
    h, w = img.shape[:2]
    out_h = max(1, int(round(h * sy)))
    out_w = max(1, int(round(w * sx)))
    yy, xx = np.meshgrid(np.arange(out_h), np.arange(out_w), indexing="ij")
    src_y = yy / sy
    src_x = xx / sx
    if interp == "bilinear":
        return sample_bilinear(img, src_y, src_x)
    return sample_nearest(img, src_y, src_x, mode="round")


def mirror_image(img: np.ndarray, horizontal: bool = False, vertical: bool = False) -> np.ndarray:
    out = img.copy()
    if horizontal:
        out = out[:, ::-1, :]
    if vertical:
        out = out[::-1, :, :]
    return out


def proses_1_menggeser(rgb: np.ndarray) -> None:
    t1 = translate_image(rgb, sx=90, sy=60)
    t2 = translate_image(rgb, sx=-80, sy=-50)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, (im, title) in zip(
        axes,
        [
            (rgb, "Citra Asli"),
            (t1, "Geser Kanan-Bawah\n(sx=+90, sy=+60)"),
            (t2, "Geser Kiri-Atas\n(sx=-80, sy=-50)"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")
    fig.suptitle("1. Menggeser Citra (Translasi)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "01_menggeser_citra.png", dpi=150)
    plt.close(fig)


def proses_2_memutar_origin(rgb: np.ndarray) -> None:
    r_pos = rotate_image(rgb, angle_deg=20, center=(0.0, 0.0), interp="round")
    r_neg = rotate_image(rgb, angle_deg=-15, center=(0.0, 0.0), interp="round")
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, (im, title) in zip(
        axes,
        [
            (rgb, "Citra Asli"),
            (r_pos, "Rotasi +20 deg\nPusat (0, 0)"),
            (r_neg, "Rotasi -15 deg\nPusat (0, 0)"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")
    fig.suptitle("2. Memutar Citra terhadap Koordinat (0, 0)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "02_memutar_citra_origin.png", dpi=150)
    plt.close(fig)


def proses_3_interpolasi_piksel(rgb: np.ndarray) -> None:
    h, w = rgb.shape[:2]
    center = (w / 2.0, h / 2.0)
    rot_round = rotate_image(rgb, angle_deg=28, center=center, interp="round")
    rot_floor = rotate_image(rgb, angle_deg=28, center=center, interp="floor")

    # Zoom potongan tepi cangkir agar efek bergerigi dari pembulatan piksel terlihat jelas.
    y1, y2, x1, x2 = 120, 220, 220, 340
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.0))
    for ax, (im, title) in zip(
        axes,
        [
            (rot_round, "Rotasi 28 deg (round)\nTampilan Penuh"),
            (rot_round[y1:y2, x1:x2], "Zoom Interpolasi round()\nTepi Tampak Bergerigi"),
            (rot_floor[y1:y2, x1:x2], "Zoom Interpolasi floor()\nPergeseran Setengah Piksel"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")
    fig.suptitle("3. Interpolasi Piksel (Nearest Neighbor: round vs floor)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "03_interpolasi_piksel.png", dpi=150)
    plt.close(fig)


def proses_4_bilinear_interpolation(rgb: np.ndarray) -> None:
    h, w = rgb.shape[:2]
    center = (w / 2.0, h / 2.0)
    rot_nn = rotate_image(rgb, angle_deg=28, center=center, interp="round")
    rot_bi = rotate_image(rgb, angle_deg=28, center=center, interp="bilinear")

    y1, y2, x1, x2 = 120, 200, 230, 330
    diff = np.abs(rot_nn.astype(np.int16) - rot_bi.astype(np.int16)).mean(axis=2)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.0))
    axes[0].imshow(rot_nn[y1:y2, x1:x2])
    axes[0].set_title("Nearest Neighbor (Zoom)\nTepi Bergerigi")
    axes[0].axis("off")

    axes[1].imshow(rot_bi[y1:y2, x1:x2])
    axes[1].set_title("Bilinear Interpolation (Zoom)\nTepi Lebih Halus")
    axes[1].axis("off")

    axes[2].imshow(diff[y1:y2, x1:x2], cmap="inferno")
    axes[2].set_title(f"Selisih Intensitas (MAE={diff.mean():.2f})\nTerkonsentrasi di Tepi")
    axes[2].axis("off")

    fig.suptitle("4. Perbandingan Nearest Neighbor vs Bilinear Interpolation", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "04_bilinear_interpolation.png", dpi=150)
    plt.close(fig)


def proses_5_rotasi_sebarang(rgb: np.ndarray) -> None:
    h, w = rgb.shape[:2]
    c_mid = (w / 2.0, h / 2.0)
    c_custom = (170.0, 130.0)
    r_mid = rotate_image(rgb, angle_deg=35, center=c_mid, interp="bilinear")
    r_custom = rotate_image(rgb, angle_deg=35, center=c_custom, interp="bilinear")

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    axes[0].imshow(rgb)
    axes[0].plot(c_mid[0], c_mid[1], "ro", markersize=6, label="Pusat citra")
    axes[0].plot(c_custom[0], c_custom[1], "ys", markersize=6, label="Titik (170, 130)")
    axes[0].legend(fontsize=8, loc="lower right")
    axes[0].set_title("Citra Asli + Titik Pusat")
    axes[0].axis("off")

    axes[1].imshow(r_mid)
    axes[1].plot(c_mid[0], c_mid[1], "ro", markersize=6)
    axes[1].set_title(f"Rotasi 35 deg\nPusat Tengah ({int(c_mid[0])}, {int(c_mid[1])})")
    axes[1].axis("off")

    axes[2].imshow(r_custom)
    axes[2].plot(c_custom[0], c_custom[1], "ys", markersize=6)
    axes[2].set_title("Rotasi 35 deg\nPusat Sebarang (170, 130)")
    axes[2].axis("off")

    fig.suptitle("5. Pemutaran Citra pada Sebarang Koordinat", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "05_rotasi_sebarang_koordinat.png", dpi=150)
    plt.close(fig)


def proses_6_memutar_utuh(rgb: np.ndarray) -> tuple[tuple[int, int], tuple[int, int]]:
    h, w = rgb.shape[:2]
    center = (w / 2.0, h / 2.0)
    r_crop = rotate_image(rgb, angle_deg=35, center=center, interp="bilinear", keep_full=False)
    r_full = rotate_image(rgb, angle_deg=35, center=center, interp="bilinear", keep_full=True)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
    for ax, (im, title) in zip(
        axes,
        [
            (rgb, f"Citra Asli\n({h} x {w} px)"),
            (r_crop, f"Rotasi 35 deg Biasa\n({r_crop.shape[0]} x {r_crop.shape[1]} px, terpotong)"),
            (r_full, f"Rotasi 35 deg Utuh\n({r_full.shape[0]} x {r_full.shape[1]} px, lengkap)"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("6. Memutar Citra Secara Utuh (Tanpa Bagian Hilang)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "06_memutar_citra_utuh.png", dpi=150)
    plt.close(fig)
    return r_crop.shape[:2], r_full.shape[:2]


def proses_7_memperbesar(rgb: np.ndarray) -> None:
    # Ambil potongan 120x160 lalu perbesar 2.5x agar beda detail terlihat langsung.
    crop = rgb[120:240, 210:370]
    zoom_nn = scale_image(crop, sx=2.5, sy=2.5, interp="round")
    zoom_bi = scale_image(crop, sx=2.5, sy=2.5, interp="bilinear")

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    for ax, (im, title) in zip(
        axes,
        [
            (crop, f"Cuplikan Asli\n({crop.shape[0]} x {crop.shape[1]} px)"),
            (zoom_nn, f"Perbesaran 2.5x (Nearest)\n({zoom_nn.shape[0]} x {zoom_nn.shape[1]} px)"),
            (zoom_bi, f"Perbesaran 2.5x (Bilinear)\n({zoom_bi.shape[0]} x {zoom_bi.shape[1]} px)"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("7. Memperbesar Citra (Zooming)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "07_memperbesar_citra.png", dpi=150)
    plt.close(fig)


def proses_8_skala_non_seragam(rgb: np.ndarray) -> tuple[int, int]:
    scaled = scale_image(rgb, sx=1.5, sy=0.65, interp="bilinear")
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), gridspec_kw={"width_ratios": [1.0, 1.35]})
    axes[0].imshow(rgb)
    axes[0].set_title(f"Citra Asli ({rgb.shape[0]} x {rgb.shape[1]} px)\nsy = 1.0, sx = 1.0")
    axes[0].axis("off")

    axes[1].imshow(scaled)
    axes[1].set_title(f"Skala Vertikal < Horizontal ({scaled.shape[0]} x {scaled.shape[1]} px)\nsy = 0.65 < sx = 1.50")
    axes[1].axis("off")

    fig.suptitle("8. Penskalaan dengan Skala Vertikal < Horizontal", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "08_skala_vertikal_kurang_horizontal.png", dpi=150)
    plt.close(fig)
    return scaled.shape[:2]


def proses_9_pencerminan(rgb: np.ndarray) -> None:
    m_h = mirror_image(rgb, horizontal=True, vertical=False)
    m_v = mirror_image(rgb, horizontal=False, vertical=True)
    m_hv = mirror_image(rgb, horizontal=True, vertical=True)

    fig, axes = plt.subplots(1, 4, figsize=(14.5, 3.6))
    for ax, (im, title) in zip(
        axes,
        [
            (rgb, "Citra Asli"),
            (m_h, "Pencerminan Horizontal\nx' = W - 1 - x"),
            (m_v, "Pencerminan Vertikal\ny' = H - 1 - y"),
            (m_hv, "Horizontal + Vertikal"),
        ],
    ):
        ax.imshow(im)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("9. Pencerminan Citra (Flipping / Mirroring)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUTPUT_DIR / "09_pencerminan_citra.png", dpi=150)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rgb = load_rgb(INPUT_PATH)

    proses_1_menggeser(rgb)
    proses_2_memutar_origin(rgb)
    proses_3_interpolasi_piksel(rgb)
    proses_4_bilinear_interpolation(rgb)
    proses_5_rotasi_sebarang(rgb)
    crop_shape, full_shape = proses_6_memutar_utuh(rgb)
    proses_7_memperbesar(rgb)
    non_uni_shape = proses_8_skala_non_seragam(rgb)
    proses_9_pencerminan(rgb)

    print("Tugas 3 Bagian B selesai (Mandiri: Naufal Elyzar / 2310817210019).")
    print(f"- Dimensi asli: {rgb.shape[0]} x {rgb.shape[1]}")
    print(f"- Dimensi rotasi 35 deg utuh: {full_shape[0]} x {full_shape[1]} (vs terpotong {crop_shape[0]} x {crop_shape[1]})")
    print(f"- Dimensi skala sy=0.65, sx=1.50: {non_uni_shape[0]} x {non_uni_shape[1]}")
    print(f"- Seluruh 9 keluaran disimpan di: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
