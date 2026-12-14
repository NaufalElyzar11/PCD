"""Tugas 2 Pengolahan Citra Digital: Operasi Piksel dan Histogram.

Nama : Naufal Elyzar
NIM  : 2310817210019

Mencakup enam proses pada slide Tugas PCD 2:
1. Konversi Citra + Menampilkan Histogram
2. Meningkatkan Kecerahan + Menampilkan Histogram
3. Meregangkan Kontras + Menampilkan Histogram
4. Kombinasi Kecerahan dan Kontras + Menampilkan Histogram
5. Membalik Citra (Citra Negatif)
6. Pemotongan (Clipping)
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


def rgb_to_gray(rgb: np.ndarray) -> np.ndarray:
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def gray_to_binary(gray: np.ndarray, threshold: int = 128) -> np.ndarray:
    return np.where(gray >= threshold, 255, 0).astype(np.uint8)


def adjust_brightness(gray: np.ndarray, beta: float) -> np.ndarray:
    out = gray.astype(np.float64) + beta
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def adjust_contrast(gray: np.ndarray, alpha: float) -> np.ndarray:
    out = alpha * gray.astype(np.float64)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def contrast_stretch_minmax(gray: np.ndarray) -> np.ndarray:
    f_min, f_max = float(gray.min()), float(gray.max())
    if f_max == f_min:
        return gray.copy()
    out = (gray.astype(np.float64) - f_min) * (255.0 / (f_max - f_min))
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def combine_brightness_contrast(gray: np.ndarray, alpha: float, beta: float) -> np.ndarray:
    out = alpha * gray.astype(np.float64) + beta
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def invert_image(gray: np.ndarray, bits: int = 8) -> np.ndarray:
    max_level = (2**bits) - 1
    if bits == 8:
        return (max_level - gray).astype(np.uint8)
    # Kuantisasi terlebih dulu ke jumlah bit target sebelum dibalik.
    step = 256 // (2**bits)
    quant = gray // step
    inverted = max_level - quant
    return np.round(inverted * (255.0 / max_level)).astype(np.uint8)


def clip_intensity(gray: np.ndarray, low: int = 60, high: int = 190) -> np.ndarray:
    out = gray.copy()
    out[gray <= low] = 0
    out[gray >= high] = 255
    return out


def plot_gray_hist(ax: plt.Axes, img: np.ndarray, title: str, color: str = "#2b4c7e") -> None:
    hist, _ = np.histogram(img.ravel(), bins=256, range=(0, 256))
    ax.bar(np.arange(256), hist, width=1.0, color=color, edgecolor="none")
    ax.set_xlim(0, 255)
    ax.set_title(title, fontsize=9.5)
    ax.set_xlabel("Intensitas (0-255)", fontsize=8.5)
    ax.set_ylabel("Jumlah Piksel", fontsize=8.5)
    ax.grid(alpha=0.25, linestyle="--")


def proses_1_konversi_dan_histogram(rgb: np.ndarray, gray: np.ndarray) -> None:
    binary = gray_to_binary(gray, threshold=128)
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.2))

    axes[0, 0].imshow(rgb)
    axes[0, 0].set_title("Citra RGB Asli")
    axes[0, 0].axis("off")

    axes[0, 1].imshow(gray, cmap="gray", vmin=0, vmax=255)
    axes[0, 1].set_title("Konversi Grayscale")
    axes[0, 1].axis("off")

    axes[0, 2].imshow(binary, cmap="gray", vmin=0, vmax=255)
    axes[0, 2].set_title("Konversi Biner (T=128)")
    axes[0, 2].axis("off")

    for ch, col, label in zip(range(3), ["red", "green", "blue"], ["R", "G", "B"]):
        hist, _ = np.histogram(rgb[:, :, ch].ravel(), bins=256, range=(0, 256))
        axes[1, 0].plot(np.arange(256), hist, color=col, linewidth=1.2, label=label)
    axes[1, 0].set_xlim(0, 255)
    axes[1, 0].set_title("Histogram RGB", fontsize=9.5)
    axes[1, 0].set_xlabel("Intensitas (0-255)", fontsize=8.5)
    axes[1, 0].set_ylabel("Jumlah Piksel", fontsize=8.5)
    axes[1, 0].legend(fontsize=8)
    axes[1, 0].grid(alpha=0.25, linestyle="--")

    plot_gray_hist(axes[1, 1], gray, "Histogram Grayscale")
    plot_gray_hist(axes[1, 2], binary, "Histogram Biner (0 dan 255)", color="#444444")

    fig.suptitle("1. Konversi Citra dan Histogram", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_konversi_citra_histogram.png", dpi=150)
    plt.close(fig)


def proses_2_kecerahan_dan_histogram(gray: np.ndarray) -> None:
    bright = adjust_brightness(gray, beta=55)
    dark = adjust_brightness(gray, beta=-55)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.2))
    pairs = [
        (gray, f"Asli (rata-rata: {gray.mean():.1f})", "#2b4c7e"),
        (bright, f"Kecerahan +55 (rata-rata: {bright.mean():.1f})", "#c86d28"),
        (dark, f"Kecerahan -55 (rata-rata: {dark.mean():.1f})", "#4b5563"),
    ]
    for idx, (img, label, col) in enumerate(pairs):
        axes[0, idx].imshow(img, cmap="gray", vmin=0, vmax=255)
        axes[0, idx].set_title(label)
        axes[0, idx].axis("off")
        plot_gray_hist(axes[1, idx], img, f"Histogram: {label.split(' (')[0]}", color=col)

    fig.suptitle("2. Meningkatkan Kecerahan (g = f + beta) dan Histogram", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_kecerahan_histogram.png", dpi=150)
    plt.close(fig)


def proses_3_kontras_dan_histogram(gray: np.ndarray) -> None:
    # Turunkan kontras dulu ke rentang sempit agar efek peregangan terlihat nyata.
    low_contrast = combine_brightness_contrast(gray, alpha=0.45, beta=70)
    high_alpha = adjust_contrast(low_contrast, alpha=1.6)
    stretched = contrast_stretch_minmax(low_contrast)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.2))
    pairs = [
        (low_contrast, f"Kontras Rendah (std: {low_contrast.std():.1f})", "#6b7280"),
        (high_alpha, f"Peregangan alpha=1.6 (std: {high_alpha.std():.1f})", "#1d6f5c"),
        (stretched, f"Linear Min-Max Stretch (std: {stretched.std():.1f})", "#2b4c7e"),
    ]
    for idx, (img, label, col) in enumerate(pairs):
        axes[0, idx].imshow(img, cmap="gray", vmin=0, vmax=255)
        axes[0, idx].set_title(label)
        axes[0, idx].axis("off")
        plot_gray_hist(axes[1, idx], img, f"Histogram: {label.split(' (')[0]}", color=col)

    fig.suptitle("3. Meregangkan Kontras dan Histogram", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_kontras_histogram.png", dpi=150)
    plt.close(fig)


def proses_4_kombinasi_dan_histogram(gray: np.ndarray) -> None:
    combo_bright = combine_brightness_contrast(gray, alpha=1.35, beta=25)
    combo_dark = combine_brightness_contrast(gray, alpha=1.35, beta=-40)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.2))
    pairs = [
        (gray, f"Asli (mean={gray.mean():.1f}, std={gray.std():.1f})", "#2b4c7e"),
        (combo_bright, f"alpha=1.35, beta=+25 (mean={combo_bright.mean():.1f})", "#b45309"),
        (combo_dark, f"alpha=1.35, beta=-40 (mean={combo_dark.mean():.1f})", "#374151"),
    ]
    for idx, (img, label, col) in enumerate(pairs):
        axes[0, idx].imshow(img, cmap="gray", vmin=0, vmax=255)
        axes[0, idx].set_title(label, fontsize=9.5)
        axes[0, idx].axis("off")
        plot_gray_hist(axes[1, idx], img, f"Histogram: {label.split(' (')[0]}", color=col)

    fig.suptitle("4. Kombinasi Kecerahan dan Kontras (g = alpha*f + beta) dan Histogram", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "04_kombinasi_kecerahan_kontras_histogram.png", dpi=150)
    plt.close(fig)


def proses_5_membalik_citra(gray: np.ndarray) -> None:
    neg_8bit = invert_image(gray, bits=8)
    neg_4bit = invert_image(gray, bits=4)

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0))
    items = [
        (gray, "Citra Grayscale Asli"),
        (neg_8bit, "Membalik Citra 8-bit\ng(y, x) = 255 - f(y, x)"),
        (neg_4bit, "Membalik Citra 4-bit\ng(y, x) = 15 - f_4bit(y, x)"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("5. Membalik Citra (Image Negative)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "05_membalik_citra.png", dpi=150)
    plt.close(fig)


def proses_6_clipping(gray: np.ndarray) -> None:
    clipped_a = clip_intensity(gray, low=60, high=190)
    clipped_b = clip_intensity(gray, low=90, high=160)

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0))
    items = [
        (gray, "Citra Grayscale Asli"),
        (clipped_a, "Clipping (f1=60, f2=190)\n<=60 jadi 0, >=190 jadi 255"),
        (clipped_b, "Clipping Ketat (f1=90, f2=160)\n<=90 jadi 0, >=160 jadi 255"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("6. Pemotongan Intensitas (Clipping)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "06_pemotongan_clipping.png", dpi=150)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rgb = load_rgb(INPUT_PATH)
    gray = rgb_to_gray(rgb)

    proses_1_konversi_dan_histogram(rgb, gray)
    proses_2_kecerahan_dan_histogram(gray)
    proses_3_kontras_dan_histogram(gray)
    proses_4_kombinasi_dan_histogram(gray)
    proses_5_membalik_citra(gray)
    proses_6_clipping(gray)

    print("Tugas 2 selesai. Seluruh 6 operasi piksel dan histogram berhasil dibuat.")
    print(f"- Statistik citra grayscale asli: min={gray.min()}, maks={gray.max()}, mean={gray.mean():.2f}, std={gray.std():.2f}")
    print(f"- Keluaran disimpan di: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
