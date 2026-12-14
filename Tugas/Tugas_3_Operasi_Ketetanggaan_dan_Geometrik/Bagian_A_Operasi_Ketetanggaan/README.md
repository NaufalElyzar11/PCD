# Tugas 3 Bagian A: Operasi Ketetanggaan Piksel (PCD 3)

- **Nama:** Naufal Elyzar
- **NIM:** 2310817210019
- **Keterangan:** Dikerjakan secara mandiri.

## Cakupan Proses
Skrip `tugas3a_operasi_ketetanggaan.py` mengimplementasikan konvolusi 2D manual dari nol dan menerapkannya pada lima topik kolom kiri slide Tugas PCD 3:

1. **Konvolusi (`output/01_konvolusi.png`):** Konvolusi 2D manual dengan kernel Sobel X dan Y, dilengkapi verifikasi numerik contoh Slide 4 PCD 3 (`g(x, y) = 40`).
2. **Filter Lolos-Bawah (`output/02_filter_lolos_bawah.png`):** Kernel rerata 3x3 (`1/9`), rerata 5x5 (`1/25`), dan Gaussian 3x3 (`1/16`) untuk meredam derau berfrekuensi tinggi.
3. **Filter Lolos-Tinggi (`output/03_filter_lolos_tinggi.png`):** Kernel Laplacian 4-ketetanggaan dan 8-ketetanggaan untuk menonjolkan tepi objek.
4. **Filter High Boost (`output/04_filter_high_boost.png`):** Penajaman citra menggunakan kernel lolos-tinggi dengan bobot pusat diperbesar (9, 10/2, dan 12/4).
5. **Efek Emboss (`output/05_efek_emboss.png`):** Kernel berpasangan negatif-positif untuk menimbulkan kesan timbul (relief) pada batas intensitas.

## Cara Menjalankan
```bash
python tugas3a_operasi_ketetanggaan.py
```
