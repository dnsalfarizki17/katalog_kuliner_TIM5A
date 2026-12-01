# Laporan Dataset — dibuat otomatis 2026-11-24T11:30:23+00:00

> **PERINGATAN: dataset hanya berisi data sintetis/SMOKE, bukan foto kuliner nyata; metriknya tidak mewakili kemampuan pengenalan makanan.**

## 1. Kategori dan sumber

| Slug kelas | Nama |
|---|---|
| nasi-kuning-samarinda | Nasi Kuning Samarinda |
| ayam-cincane | Ayam Cincane |
| amplang-samarinda | Amplang Samarinda |

- Sumber (kolom `source`): SINTETIS-SMOKE
- Lisensi yang muncul: CC0-1.0
- Cara pengumpulan data / persetujuan kontributor: **[DIISI KELOMPOK]**

## 2. Jumlah per kelas dan per split

| Kelas | Train | Val | Test | Total | Grup (manifest) |
|---|---|---|---|---|---|
| nasi-kuning-samarinda | 12 | 6 | 12 | 30 | 10 |
| ayam-cincane | 12 | 6 | 12 | 30 | 10 |
| amplang-samarinda | 12 | 6 | 12 | 30 | 10 |

- Syarat test set independen (≥30 total, ≥10/kelas): **TERPENUHI** ({'nasi-kuning-samarinda': 12, 'ayam-cincane': 12, 'amplang-samarinda': 12})
- Seed split: 42 · jumlah grup efektif per split: {'train': 12, 'val': 6, 'test': 8}

## 3. Pencegahan kebocoran data

- Grup efektif yang tersebar di >1 split: **0** (harus 0)
- Grup lintas kelas: 0
- Duplikat persis: 0 himpunan · hampir-duplikat (dHash ≤ 5): 90 pasangan — digabung ke satu grup saat split
- Mean/std normalisasi dihitung dari split train saja (`AI/models/preprocess.json`).

## 4. Keragaman data

Kolom `background` tidak ada pada manifest.

- Hidangan yang mirip antar kelas / kasus sulit yang sengaja disertakan: **[DIISI KELOMPOK]**

## 5. Hasil audit

- ERROR: 0 · peringatan: 4
  - Peringatan: kolom 'background' tidak ada: variasi latar tidak dapat diaudit (proposal bagian 4)
  - Peringatan: 90 pasangan hampir-duplikat; split akan menggabungkannya ke satu grup (contoh: [['nasi-kuning-samarinda/nasi-kuning-samarinda_g00_0.jpg', 'nasi-kuning-samarinda/nasi-kuning-samarinda_g00_1.jpg'], ['nasi-kuning-samarinda/nasi-kuning-samarinda_g00_0.jpg', 'nasi-kuning-samarinda/nasi-kuning-samarinda_g00_2.jpg'], ['nasi-kuning-samarinda/nasi-kuning-samarinda_g00_1.jpg', 'nasi-kuning-samarinda/nasi-kuning-samarinda_g00_2.jpg']])
  - Peringatan: 14 pasangan hampir-duplikat berbeda group_id -> digabung otomatis saat split agar tidak bocor
  - Peringatan: 13 pasangan mirip (jarak dHash 3-5) dengan label berbeda: periksa manual apakah label ambigu ([['nasi-kuning-samarinda/nasi-kuning-samarinda_g06_0.jpg', 'ayam-cincane/ayam-cincane_g08_1.jpg'], ['nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg', 'ayam-cincane/ayam-cincane_g08_0.jpg'], ['nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg', 'ayam-cincane/ayam-cincane_g08_2.jpg']])

## 6. Keterbatasan dan etika

- Keterbatasan dataset (ukuran, bias latar/pencahayaan, cakupan daerah): **[DIISI KELOMPOK]**
- Foto tidak memuat wajah/data pribadi/lokasi GPS (EXIF dibersihkan sebelum publikasi): **[DIISI KELOMPOK]**
- Persetujuan penggunaan oleh kontributor: **[DIISI KELOMPOK]**

## 7. Bukti reproduksibilitas

- SHA-256 manifest: `5dbce9de326555bc9fbef00f12e4009b194905fdd5f0b579ef24146ac828bf7f`
- SHA-256 splits: `e25bb95a0e66d38e7c74e99e589b9c1b5f15e9243ad9778f779a26ff2c60a2a3`
