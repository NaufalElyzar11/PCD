"""Tugas 3 Bagian A Pengolahan Citra Digital: Operasi Ketetanggaan Piksel.

Nama  : Naufal Elyzar
NIM   : 2310817210019
Mode  : Mandiri

Mencakup lima proses pada kolom kiri slide Tugas PCD 3:
1. Konvolusi 2D
2. Filter Lolos-Bawah (Low-Pass Filter)
3. Filter Lolos-Tinggi (High-Pass Filter)
4. Filter High Boost
5. Efek Emboss
"""

from pathlib import Path
import cv2
import matplotlib.pyplot as plt
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "citra_input.jpg"
OUTPUT_DIR = BASE_DIR / "output"


def load_grayscale(path: Path) -> np.ndarray:
    bgr = cv2.imread(str(path))
    if bgr is None:
        raise FileNotFoundError(f"Citra tidak ditemukan: {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def convolve2d_manual(image: np.ndarray, kernel: np.ndarray, flip_kernel: bool = False) -> np.ndarray:
    # Mode korelasi langsung dipakai secara default agar sejajar dengan contoh perhitungan di slide PCD 3.
    k = np.flip(kernel) if flip_kernel else kernel
    kh, kw = k.shape
    pad_h, pad_w = kh // 2, kw // 2
    padded = np.pad(image.astype(np.float64), ((pad_h, pad_h), (pad_w, pad_w)), mode="edge")
    h, w = image.shape
    acc = np.zeros((h, w), dtype=np.float64)
    for r in range(kh):
        for c in range(kw):
            acc += k[r, c] * padded[r : r + h, c : c + w]
    return acc


def to_uint8(arr: np.ndarray) -> np.ndarray:
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def verifikasi_contoh_slide_konvolusi() -> float:
    # Matriks 3x3 contoh konvolusi (nilai 76 sesuai baris tengah pada Slide 15 PCD 3).
    patch = np.array(
        [
            [62, 60, 60],
            [60, 68, 76],
            [55, 50, 65],
        ],
        dtype=np.float64,
    )
    kernel_sobel_x = np.array(
        [
            [-1, 0, 1],
            [-2, 0, 2],
            [-1, 0, 1],
        ],
        dtype=np.float64,
    )
    return float(np.sum(patch * kernel_sobel_x))


def proses_1_konvolusi(gray: np.ndarray) -> None:
    sobel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
    sobel_y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64)

    gx = convolve2d_manual(gray, sobel_x)
    gy = convolve2d_manual(gray, sobel_y)
    mag = np.sqrt(gx**2 + gy**2)

    fig, axes = plt.subplots(1, 4, figsize=(14.5, 3.6))
    items = [
        (gray, "Grayscale Asli"),
        (to_uint8(np.abs(gx)), "Konvolusi Kernel Sobel X\n(Tepi Vertikal)"),
        (to_uint8(np.abs(gy)), "Konvolusi Kernel Sobel Y\n(Tepi Horizontal)"),
        (to_uint8(mag), "Magnitudo Gradien\nsqrt(Gx^2 + Gy^2)"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("1. Konvolusi 2D Manual", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_konvolusi.png", dpi=150)
    plt.close(fig)


def proses_2_low_pass(gray: np.ndarray) -> None:
    rng = np.random.default_rng(42)
    noisy = to_uint8(gray.astype(np.float64) + rng.normal(0, 18, size=gray.shape))

    k_mean3 = np.ones((3, 3), dtype=np.float64) / 9.0
    k_mean5 = np.ones((5, 5), dtype=np.float64) / 25.0
    k_gauss3 = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], dtype=np.float64) / 16.0

    lp_mean3 = to_uint8(convolve2d_manual(noisy, k_mean3))
    lp_mean5 = to_uint8(convolve2d_manual(noisy, k_mean5))
    lp_gauss3 = to_uint8(convolve2d_manual(noisy, k_gauss3))

    fig, axes = plt.subplots(1, 4, figsize=(14.5, 3.6))
    items = [
        (noisy, "Citra Berderau (Gaussian)"),
        (lp_mean3, "Low-Pass Mean 3x3\n(1/9)"),
        (lp_mean5, "Low-Pass Mean 5x5\n(1/25)"),
        (lp_gauss3, "Low-Pass Gaussian 3x3\n(1/16)"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("2. Filter Lolos-Bawah (Low-Pass Filter)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_filter_lolos_bawah.png", dpi=150)
    plt.close(fig)


def proses_3_high_pass(gray: np.ndarray) -> None:
    k_hp4 = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], dtype=np.float64)
    k_hp8 = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]], dtype=np.float64)

    hp4 = to_uint8(np.abs(convolve2d_manual(gray, k_hp4)))
    hp8 = to_uint8(np.abs(convolve2d_manual(gray, k_hp8)))

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.8))
    items = [
        (gray, "Grayscale Asli"),
        (hp4, "High-Pass 4-Ketetanggaan\nPusat = 4"),
        (hp8, "High-Pass 8-Ketetanggaan\nPusat = 8"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("3. Filter Lolos-Tinggi (High-Pass Filter)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_filter_lolos_tinggi.png", dpi=150)
    plt.close(fig)


def proses_4_high_boost(gray: np.ndarray) -> None:
    # Kernel high-boost menggunakan bobot pusat lebih besar dari jumlah bobot tetangga negatif (8).
    k_hb_9 = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]], dtype=np.float64)
    k_hb_10 = np.array([[-1, -1, -1], [-1, 10, -1], [-1, -1, -1]], dtype=np.float64) / 2.0
    k_hb_12 = np.array([[-1, -1, -1], [-1, 12, -1], [-1, -1, -1]], dtype=np.float64) / 4.0

    hb9 = to_uint8(convolve2d_manual(gray, k_hb_9))
    hb10 = to_uint8(convolve2d_manual(gray, k_hb_10))
    hb12 = to_uint8(convolve2d_manual(gray, k_hb_12))

    fig, axes = plt.subplots(1, 4, figsize=(14.5, 3.6))
    items = [
        (gray, "Grayscale Asli"),
        (hb9, "High Boost (Pusat=9)\nPenajaman Kuat"),
        (hb10, "High Boost (Pusat=10, /2)\nPenajaman Sedang"),
        (hb12, "High Boost (Pusat=12, /4)\nPenajaman Halus"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("4. Filter High Boost (Penajaman Citra)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "04_filter_high_boost.png", dpi=150)
    plt.close(fig)


def proses_5_emboss(gray: np.ndarray) -> None:
    k_emboss_a = np.array([[-1, 0, 0], [0, 0, 0], [0, 0, 1]], dtype=np.float64)
    k_emboss_b = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]], dtype=np.float64)

    # Tambahkan offset 128 pada kernel bersum 0 agar daerah datar tampil abu-abu netral.
    emboss_a = to_uint8(convolve2d_manual(gray, k_emboss_a) + 128.0)
    emboss_b = to_uint8(convolve2d_manual(gray, k_emboss_b))

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.8))
    items = [
        (gray, "Grayscale Asli"),
        (emboss_a, "Emboss Diagonal Dasar\n[[-1,0,0],[0,0,0],[0,0,1]] + 128"),
        (emboss_b, "Emboss Relief Kuat\n[[-2,-1,0],[-1,1,1],[0,1,2]]"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("5. Efek Emboss", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "05_efek_emboss.png", dpi=150)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    gray = load_grayscale(INPUT_PATH)

    contoh_val = verifikasi_contoh_slide_konvolusi()
    proses_1_konvolusi(gray)
    proses_2_low_pass(gray)
    proses_3_high_pass(gray)
    proses_4_high_boost(gray)
    proses_5_emboss(gray)

    print("Tugas 3 Bagian A selesai (Mandiri: Naufal Elyzar / 2310817210019).")
    print(f"- Verifikasi contoh Slide 4 PCD 3 (konvolusi 3x3): g(x, y) = {contoh_val:.0f} (sesuai slide = 40)")
    print(f"- Keluaran disimpan di: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
