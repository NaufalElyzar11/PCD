"""Tugas 1 Pengolahan Citra Digital: Pengenalan Dasar Citra.

Nama : Naufal Elyzar
NIM  : 2310817210019

Mencakup enam proses pada materi PCD 1:
1. Citra Biner
2. Citra RGB
3. Citra Tingkat Keabuan (Grayscale)
4. Kuantisasi Citra
5. Kualitas Citra (Resolusi Spasial)
6. Representasi Citra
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


def rgb_to_grayscale(rgb: np.ndarray) -> np.ndarray:
    # Bobot luminansi ITU-R BT.601 mengikuti kepekaan mata manusia.
    r = rgb[:, :, 0].astype(np.float64)
    g = rgb[:, :, 1].astype(np.float64)
    b = rgb[:, :, 2].astype(np.float64)
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def grayscale_to_binary(gray: np.ndarray, threshold: int = 128) -> np.ndarray:
    return np.where(gray >= threshold, 255, 0).astype(np.uint8)


def quantize_gray(gray: np.ndarray, bits: int) -> np.ndarray:
    levels = 2**bits
    step = 256 // levels
    indices = gray // step
    if levels == 1:
        return np.zeros_like(gray)
    # Petakan kembali ke rentang penuh 0..255 agar kontras perbandingan adil.
    quantized = np.round(indices * (255.0 / (levels - 1)))
    return np.clip(quantized, 0, 255).astype(np.uint8)


def compute_mse_psnr(original: np.ndarray, degraded: np.ndarray) -> tuple[float, float]:
    diff = original.astype(np.float64) - degraded.astype(np.float64)
    mse = float(np.mean(diff**2))
    if mse == 0.0:
        return 0.0, float("inf")
    psnr = float(10.0 * np.log10((255.0**2) / mse))
    return mse, psnr


def degrade_spatial_resolution(gray: np.ndarray, factor: int) -> tuple[np.ndarray, tuple[int, int]]:
    h, w = gray.shape
    small_h, small_w = max(1, h // factor), max(1, w // factor)
    downsampled = cv2.resize(gray, (small_w, small_h), interpolation=cv2.INTER_AREA)
    restored = cv2.resize(downsampled, (w, h), interpolation=cv2.INTER_NEAREST)
    return restored, (small_h, small_w)


def proses_citra_biner(gray: np.ndarray) -> None:
    thresholds = [50, 128, 200]
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.6))
    axes[0].imshow(gray, cmap="gray", vmin=0, vmax=255)
    axes[0].set_title("Grayscale Asli")
    axes[0].axis("off")

    for ax, t in zip(axes[1:], thresholds):
        binary = grayscale_to_binary(gray, t)
        white_pct = 100.0 * np.mean(binary == 255)
        ax.imshow(binary, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"Biner (T={t})\nPutih: {white_pct:.1f}%")
        ax.axis("off")

    fig.suptitle("1. Citra Biner (Thresholding)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_citra_biner.png", dpi=150)
    plt.close(fig)


def proses_citra_rgb(rgb: np.ndarray) -> None:
    zeros = np.zeros(rgb.shape[:2], dtype=np.uint8)
    r_vis = np.stack([rgb[:, :, 0], zeros, zeros], axis=-1)
    g_vis = np.stack([zeros, rgb[:, :, 1], zeros], axis=-1)
    b_vis = np.stack([zeros, zeros, rgb[:, :, 2]], axis=-1)

    fig, axes = plt.subplots(1, 4, figsize=(14, 3.6))
    items = [
        (rgb, f"Citra RGB Asli\n{rgb.shape[1]}x{rgb.shape[0]}x3"),
        (r_vis, f"Kanal Merah (R)\nRata-rata: {rgb[:, :, 0].mean():.1f}"),
        (g_vis, f"Kanal Hijau (G)\nRata-rata: {rgb[:, :, 1].mean():.1f}"),
        (b_vis, f"Kanal Biru (B)\nRata-rata: {rgb[:, :, 2].mean():.1f}"),
    ]
    for ax, (img, title) in zip(axes, items):
        ax.imshow(img)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("2. Citra RGB dan Pemisahan Kanal Warna", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_citra_rgb.png", dpi=150)
    plt.close(fig)


def proses_citra_grayscale(rgb: np.ndarray, gray: np.ndarray) -> None:
    gray_avg = np.round(rgb.astype(np.float64).mean(axis=2)).astype(np.uint8)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    items = [
        (rgb, None, "Citra RGB Asli"),
        (gray, "gray", f"Grayscale Luminansi\nMin={gray.min()}, Maks={gray.max()}"),
        (gray_avg, "gray", f"Grayscale Rata-rata\nMin={gray_avg.min()}, Maks={gray_avg.max()}"),
    ]
    for ax, (img, cmap, title) in zip(axes, items):
        ax.imshow(img, cmap=cmap, vmin=0, vmax=255 if cmap else None)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle("3. Citra Tingkat Keabuan (Grayscale)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_citra_grayscale.png", dpi=150)
    plt.close(fig)


def proses_kuantisasi(gray: np.ndarray) -> list[tuple[int, int, float, float]]:
    bit_list = [8, 4, 2, 1]
    stats = []
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.8))

    for ax, bits in zip(axes, bit_list):
        q = quantize_gray(gray, bits)
        mse, psnr = compute_mse_psnr(gray, q)
        levels = 2**bits
        stats.append((bits, levels, mse, psnr))
        psnr_str = "Inf" if np.isinf(psnr) else f"{psnr:.2f} dB"
        ax.imshow(q, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{bits}-bit ({levels} aras)\nPSNR: {psnr_str}")
        ax.axis("off")

    fig.suptitle("4. Kuantisasi Citra Berdasarkan Jumlah Bit", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "04_kuantisasi_citra.png", dpi=150)
    plt.close(fig)
    return stats


def proses_kualitas_citra(gray: np.ndarray) -> list[tuple[int, tuple[int, int], float, float]]:
    factors = [1, 2, 4, 8, 16]
    stats = []
    fig, axes = plt.subplots(1, 5, figsize=(15, 3.5))

    for ax, factor in zip(axes, factors):
        if factor == 1:
            degraded = gray
            res = gray.shape
        else:
            degraded, res = degrade_spatial_resolution(gray, factor)
        mse, psnr = compute_mse_psnr(gray, degraded)
        stats.append((factor, res, mse, psnr))
        psnr_str = "Asli" if np.isinf(psnr) else f"{psnr:.2f} dB"
        ax.imshow(degraded, cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{res[0]}x{res[1]} px\nPSNR: {psnr_str}")
        ax.axis("off")

    fig.suptitle("5. Kualitas Citra Berdasarkan Resolusi Spasial (m x n)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "05_kualitas_citra.png", dpi=150)
    plt.close(fig)
    return stats


def proses_representasi_citra(gray: np.ndarray) -> np.ndarray:
    # Potongan 12x12 di area tepi cangkir agar variasi intensitas terlihat kontras.
    y0, x0 = 180, 260
    patch = gray[y0 : y0 + 12, x0 : x0 + 12]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.0, 1.3]})
    axes[0].imshow(gray, cmap="gray", vmin=0, vmax=255)
    rect = plt.Rectangle((x0, y0), 12, 12, linewidth=2, edgecolor="red", facecolor="none")
    axes[0].add_patch(rect)
    axes[0].set_title(f"Lokasi Cuplikan 12x12\nKoordinat (y={y0}..{y0+11}, x={x0}..{x0+11})")
    axes[0].set_xlabel("x (kolom)")
    axes[0].set_ylabel("y (baris)")

    axes[1].imshow(patch, cmap="gray", vmin=0, vmax=255)
    for row in range(patch.shape[0]):
        for col in range(patch.shape[1]):
            val = int(patch[row, col])
            txt_color = "white" if val < 128 else "black"
            axes[1].text(col, row, str(val), ha="center", va="center", color=txt_color, fontsize=7)
    axes[1].set_title("Matriks Intensitas f(y, x) pada Cuplikan 12x12")
    axes[1].set_xticks(range(12))
    axes[1].set_yticks(range(12))
    axes[1].set_xlabel("x relatif (kolom)")
    axes[1].set_ylabel("y relatif (baris)")

    fig.suptitle("6. Representasi Citra Digital sebagai Matriks 2D f(y, x)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "06_representasi_citra.png", dpi=150)
    plt.close(fig)
    return patch


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rgb = load_rgb(INPUT_PATH)
    gray = rgb_to_grayscale(rgb)

    proses_citra_biner(gray)
    proses_citra_rgb(rgb)
    proses_citra_grayscale(rgb, gray)
    q_stats = proses_kuantisasi(gray)
    r_stats = proses_kualitas_citra(gray)
    patch = proses_representasi_citra(gray)

    print("Tugas 1 selesai. Ringkasan pengukuran:")
    print(f"- Dimensi citra RGB: {rgb.shape[0]} x {rgb.shape[1]} x {rgb.shape[2]} (dtype: {rgb.dtype})")
    print(f"- Rentang intensitas grayscale: {gray.min()} sampai {gray.max()}")
    print("- Contoh nilai piksel cuplikan 12x12: f(0,0) =", int(patch[0, 0]), ", f(6,6) =", int(patch[6, 6]))
    print("\nKuantisasi:")
    for bits, levels, mse, psnr in q_stats:
        psnr_str = "Inf" if np.isinf(psnr) else f"{psnr:.2f} dB"
        print(f"  {bits}-bit ({levels:3d} aras) -> MSE: {mse:8.2f}, PSNR: {psnr_str}")
    print("\nKualitas Citra (Resolusi Spasial):")
    for factor, (sh, sw), mse, psnr in r_stats:
        psnr_str = "Inf" if np.isinf(psnr) else f"{psnr:.2f} dB"
        print(f"  Skala 1/{factor:2d} ({sh:3d}x{sw:3d}) -> MSE: {mse:8.2f}, PSNR: {psnr_str}")
    print(f"\nSeluruh keluaran disimpan di: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
