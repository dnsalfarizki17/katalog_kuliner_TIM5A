# Laporan Dataset — dibuat otomatis 2026-11-22T12:45:19+00:00

> **STATUS: DATASET BELUM DIISI (0 FOTO)**
> Konfigurasi 3 kategori kuliner resmi telah dikunci, namun berkas foto nyata belum dimasukkan ke dalam `AI/dataset/raw/`.

## 1. Kategori Resmi Terdaftar

| Slug kelas | Nama Resmi |
|---|---|
| nasi-kuning-samarinda | Nasi Kuning Samarinda |
| ayam-cincane | Ayam Cincane |
| amplang-samarinda | Amplang Samarinda |

## 2. Status Infrastruktur Dataset

- **Total foto:** 0
- **Manifest:** Tersedia (`AI/dataset/manifest.csv`)
- **Direktori kelas:**
  - `AI/dataset/raw/nasi-kuning-samarinda/`
  - `AI/dataset/raw/ayam-cincane/`
  - `AI/dataset/raw/amplang-samarinda/`

## 3. Langkah Berikutnya oleh Kelompok 7

1. Masukkan foto nyata ke dalam direktori kelas masing-masing (minimal 30 foto/kelas, ≥5 grup berbeda).
2. Isi metadata pada `AI/dataset/manifest.csv` (lihat `AI/dataset/README.md`).
3. Jalankan `python AI/scripts/audit_dataset.py` untuk memvalidasi integritas data.
4. Jalankan `python AI/scripts/make_splits.py` untuk pembagian train/val/test berbasis grup.
5. Jalankan ulang skrip ini untuk menghasilkan metrik dataset lengkap.
