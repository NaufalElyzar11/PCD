# Tugas 2: Operasi Piksel dan Histogram (PCD 2)

- **Nama:** Naufal Elyzar
- **NIM:** 2310817210019

## Cakupan Proses
Skrip `tugas2_operasi_piksel_histogram.py` mengerjakan seluruh enam poin pada slide Tugas PCD 2:

1. **Konversi Citra + Menampilkan Histogram (`output/01_konversi_citra_histogram.png`):** Konversi RGB ke Grayscale dan Biner (`T = 128`) disertai histogram masing-masing.
2. **Meningkatkan Kecerahan + Menampilkan Histogram (`output/02_kecerahan_histogram.png`):** Operasi `g(y, x) = clip(f(y, x) + beta, 0, 255)` dengan `beta = +55` dan `-55`, menampilkan pergeseran histogram ke kanan dan ke kiri.
3. **Meregangkan Kontras + Menampilkan Histogram (`output/03_kontras_histogram.png`):** Peregangan kontras dengan faktor pengali `alpha = 1.6` serta linear min-max stretching pada citra berkontras rendah, menampilkan pelebaran sebaran histogram.
4. **Kombinasi Kecerahan dan Kontras + Menampilkan Histogram (`output/04_kombinasi_kecerahan_kontras_histogram.png`):** Operasi gabungan `g(y, x) = clip(alpha * f(y, x) + beta, 0, 255)` untuk `alpha = 1.35` dengan `beta = +25` dan `beta = -40`.
5. **Membalik Citra (`output/05_membalik_citra.png`):** Citra negatif 8-bit (`255 - f(y, x)`) serta perbandingan untuk 4-bit (`15 - f_4bit(y, x)`).
6. **Pemotongan / Clipping (`output/06_pemotongan_clipping.png`):** Menjadikan intensitas `<= f1` bernilai `0` dan `>= f2` bernilai `255`, sementara intensitas di antara keduanya dipertahankan.

## Cara Menjalankan
```bash
python tugas2_operasi_piksel_histogram.py
```
