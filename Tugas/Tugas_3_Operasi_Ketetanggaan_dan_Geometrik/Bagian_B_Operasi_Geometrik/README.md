# Tugas 3 Bagian B: Operasi Geometrik Citra dan Materi Presentasi (PCD 3 / PCD 4)

- **Nama:** Naufal Elyzar
- **NIM:** 2310817210019
- **Keterangan:** Dikerjakan secara mandiri.

## Isi Folder
- `tugas3b_operasi_geometrik.py`: Implementasi sembilan operasi geometrik dari nol menggunakan NumPy (pemetaan balik, interpolasi nearest neighbor, dan interpolasi bilinear tanpa `cv2.warpAffine`).
- `output/01_menggeser_citra.png` sampai `output/09_pencerminan_citra.png`: Hasil visual seluruh sembilan proses.
- `Presentasi_Operasi_Geometrik_Naufal_Elyzar.pdf`: Slide presentasi 16:9 (12 halaman) berisi definisi, rumus, cara kerja, dan hasil visual setiap operasi geometrik.
- `buat_presentasi_geometrik.py`: Skrip pembuat ulang file PDF presentasi.

## Daftar 9 Proses yang Diimplementasikan
1. Menggeser citra (Translasi)
2. Memutar citra terhadap koordinat `(0, 0)`
3. Interpolasi piksel (`round` vs `floor`)
4. Bilinear interpolation
5. Pemutaran citra pada sebarang koordinat
6. Memutar citra secara utuh (tanpa bagian terpotong)
7. Memperbesar citra
8. Penskalaan dengan skala vertikal < horizontal
9. Pencerminan citra (horizontal, vertikal, dan gabungan)

## Cara Menjalankan
```bash
python tugas3b_operasi_geometrik.py
python buat_presentasi_geometrik.py
```
