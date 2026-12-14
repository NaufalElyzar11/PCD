# Tugas 1: Pengolahan Citra Dasar (PCD 1)

- **Nama:** Naufal Elyzar
- **NIM:** 2310817210019

## Cakupan Proses
Skrip `tugas1_dasar_citra.py` mengimplementasikan seluruh enam topik pada slide Tugas PCD 1 menggunakan Python (NumPy, OpenCV, Matplotlib):

1. **Citra Biner (`output/01_citra_biner.png`):** Konversi grayscale ke citra biner dua nilai (hitam 0 dan putih 255) dengan ambang batas `T = 50`, `128`, dan `200`.
2. **Citra RGB (`output/02_citra_rgb.png`):** Pemisahan kanal warna Merah (R), Hijau (G), dan Biru (B) masing-masing 8-bit (0 sampai 255).
3. **Citra Tingkat Keabuan (`output/03_citra_grayscale.png`):** Konversi RGB ke grayscale menggunakan rumus luminansi `0.299R + 0.587G + 0.114B` dibandingkan dengan rata-rata tiga kanal.
4. **Kuantisasi Citra (`output/04_kuantisasi_citra.png`):** Pengurangan jumlah bit dari 8-bit (256 aras) menjadi 4-bit (16 aras), 2-bit (4 aras), dan 1-bit (2 aras) disertai nilai MSE dan PSNR.
5. **Kualitas Citra (`output/05_kualitas_citra.png`):** Pengaruh penurunan resolusi spasial (`m x n`) pada faktor 1/2, 1/4, 1/8, dan 1/16 terhadap ketajaman visual serta nilai MSE dan PSNR.
6. **Representasi Citra (`output/06_representasi_citra.png`):** Visualisasi matriks intensitas 2D `f(y, x)` pada cuplikan 12x12 piksel dengan sistem koordinat kiri-atas `(0, 0)`.

## Cara Menjalankan
```bash
python tugas1_dasar_citra.py
```
