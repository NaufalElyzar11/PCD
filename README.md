# Pengolahan Citra Digital (PCD) — Proyek UAS & Praktikum

- **Nama:** Naufal Elyzar
- **NIM:** 2310817210019
- **Program Studi:** Teknologi Informasi, Fakultas Teknik, Universitas Lambung Mangkurat
- **Repository GitHub:** https://github.com/NaufalElyzar11/PCD
- **Unggahan Poster Mading di LinkedIn:** https://lnkd.in/p/dxMpU9Dt

---

## Ringkasan Proyek UAS

**Judul:** *Segmentasi Area Genangan Banjir pada Citra Udara Menggunakan K-Means Clustering pada Ruang Warna CIE L\*a\*b\* dan Ekstraksi Fitur Tekstur GLCM*

Proyek ini mengimplementasikan pipeline pengolahan citra klasik (non-deep learning, tanpa GPU) pada **Flood Area Segmentation Dataset** (Faizal Karim, Kaggle, 2022; 290 pasang citra udara RGB dan *ground-truth mask*, dibagi 58 citra kalibrasi / 232 citra uji) dengan tahapan utama:

1. **Prapemrosesan:** *Resize* `512 × 512` px, *Median Filter* `5 × 5`, konversi ruang warna RGB → CIE L\*a\*b\*, dan *CLAHE* pada kanal `L*`.
2. **Segmentasi:** Normalisasi *z-score*, *K-Means++ Clustering* (`K=2` dan `K=3`), seleksi klaster air otomatis berbasis profil kalibrasi warna & gradien, serta operasi morfologi *Closing* (`7 × 7`) dan *Opening* (`5 × 5`).
3. **Ekstraksi Fitur & Evaluasi:** *Masked GLCM* (32 level, 4 sudut: 0°, 45°, 90°, 135°) untuk karakterisasi tekstur permukaan air (*Contrast, Correlation, Energy, Homogeneity*) serta estimasi *Flood Coverage Ratio* (FCR).

### Ringkasan Hasil Evaluasi (232 Citra Uji)

| Metode | Recall | F1-Score | IoU | MAE Luas |
|---|---:|---:|---:|---:|
| Otsu Grayscale (Baseline) | 76,7% | 63,0% | 50,1% | 16,04 pp |
| K-Means RGB (Baseline) | 79,4% | 61,5% | 48,4% | 20,79 pp |
| K-Means a\*b\* Saja | 59,4% | 48,2% | 37,6% | 21,61 pp |
| L\*a\*b\* Tanpa CLAHE | 79,8% | 62,3% | 50,1% | 21,60 pp |
| **Usulan P1: CLAHE + L\*a\*b\* + K-Means (K=2)** | **84,8%** | **65,5%** | **52,5%** | 21,60 pp |
| **Usulan P2: CLAHE + L\*a\*b\* + K-Means (K=3)** | 70,3% | 62,0% | 49,8% | **14,24 pp** |

---

## Struktur Repository

```text
PCD/
├── UAS/
│   ├── src/
│   │   ├── flood_pipeline.py                          # Pipeline utama prapemrosesan, segmentasi, GLCM, evaluasi
│   │   ├── generate_figures.py                        # Pembangkit grafik & visualisasi evaluasi (BAB IV)
│   │   ├── generate_paired_before_after.py            # Pembangkit pasangan citra before-after
│   │   ├── build_laporan_uas_lengkap.py               # Skrip pembangkit dokumen Laporan UAS BAB I–V
│   │   ├── Implementasi_Segmentasi_Banjir_Colab.ipynb # Notebook mandiri siap jalan di Google Colab
│   │   └── Implementasi_Segmentasi_Banjir_UAS.ipynb   # Notebook implementasi UAS lokal
│   ├── app/                                           # Aplikasi GUI web lokal untuk demo interaktif pipeline
│   ├── assets/                                        # Flowchart metodologi & aset visual
│   ├── results/                                       # Tabel evaluasi CSV/JSON & figur hasil eksperimen
│   ├── run_gui.py                                     # Entry point GUI interaktif UAS
│   ├── Jalankan_GUI_UAS.bat                           # Peluncur cepat GUI pada Windows
│   ├── Laporan_UAS_PCD_Naufal_Elyzar.pdf              # Laporan Akhir UAS (BAB I–V)
│   └── Poster_Mading_UAS_PCD_Naufal_Elyzar.jpg        # Poster Mading A3 Landscape
├── Tugas/
│   ├── Tugas_1_Dasar_Citra/
│   ├── Tugas_2_Operasi_Piksel_dan_Histogram/
│   ├── Tugas_3_Operasi_Ketetanggaan_dan_Geometrik/
│   ├── Tugas_4_Review_Jurnal_Segmentasi/
│   ├── DAFTAR_LINK_COLAB.md
│   └── README.md
├── requirements.txt
└── README.md
```

---

## Link Google Colab Praktikum (Akses Publik: Viewer)

- **Folder Google Drive (Semua Notebook):** https://drive.google.com/drive/folders/1W6mjjJpKxLc7rB0py-luGZqA8syy61lU

| No | Tugas Praktikum | Link Google Colab |
|---|---|---|
| 1 | Tugas 1: Pengenalan Dasar Citra | https://colab.research.google.com/drive/1C_KhpgJ2rzU5l4o3dUUxYP_k-EaAr62o |
| 2 | Tugas 2: Operasi Piksel dan Histogram | https://colab.research.google.com/drive/1HrsqX-qOZ1W-_keCgTdJ43eMFS2S7hTW |
| 3 | Tugas 3A: Operasi Ketetanggaan | https://colab.research.google.com/drive/19QJvOzcX6iGoBbxRsvufBsSObXyjfezb |
| 4 | Tugas 3B: Operasi Geometrik | https://colab.research.google.com/drive/16_YDM5QJrt8Q07MrO9Qe6fsF1gG3EiWu |
| 5 | Tugas 4: Review 4 Artikel Segmentasi PCB | https://colab.research.google.com/drive/1Fw1s_ylGUp-hSY-or_AmxIphU6IK8FXC |

---

## Cara Menjalankan Lokal

### 1. Instalasi Dependensi
```bash
pip install -r requirements.txt
```

### 2. Menjalankan Pipeline UAS
Unduh *Flood Area Segmentation Dataset* (Faizal Karim, Kaggle, 2022) lalu jalankan:
```bash
python UAS/src/flood_pipeline.py
```

### 3. Menjalankan Aplikasi GUI Interaktif UAS
```bash
python UAS/run_gui.py
```
Atau klik ganda `UAS/Jalankan_GUI_UAS.bat` pada Windows.
