# Petunjuk Pengumpulan & Rekayasa Dataset Kuliner Lokal

Dokumen panduan ini ditujukan bagi anggota Kelompok 7 untuk memasukkan foto kuliner asli, memvalidasi integritas data, dan mempersiapkan pipeline data sebelum proses training model AI (CNN dan SVM).

---

## 1. Tiga Kategori Kuliner Resmi

Berdasarkan keputusan final proyek per 22 November 2026, berikut adalah 3 kelas resmi klasifikasi AI:

| Class ID | Nama Kategori Resmi | Label Slug | Direktori Penyimpanan |
|---|---|---|---|
| **0** | **Nasi Kuning Samarinda** | `nasi-kuning-samarinda` | `AI/dataset/raw/nasi-kuning-samarinda/` |
| **1** | **Ayam Cincane** | `ayam-cincane` | `AI/dataset/raw/ayam-cincane/` |
| **2** | **Amplang Samarinda** | `amplang-samarinda` | `AI/dataset/raw/amplang-samarinda/` |

> [!IMPORTANT]
> Urutan kelas di atas (0, 1, 2) bersifat tetap dan terikat dengan bobot output layer CNN dan SVM. Jangan menukar urutan atau mengubah slug tanpa pelatihan ulang terpadu.

---

## 2. Struktur Direktori Dataset

```
AI/dataset/
├── README.md                      # Panduan ini
├── MANIFEST_SPEC.md               # Spesifikasi detail kolom manifest
├── manifest.csv                   # Manifest data aktual (diisi oleh kelompok)
├── manifest.template.csv          # Template kosong header
├── raw/                           # Foto asli sebelum augmentasi/split
│   ├── nasi-kuning-samarinda/     # Foto Nasi Kuning Samarinda
│   ├── ayam-cincane/              # Foto Ayam Cincane
│   └── amplang-samarinda/         # Foto Amplang Samarinda
├── processed/                     # Hasil preprocessing (bila diperlukan)
└── splits/                        # Hasil split data (splits.csv, split_meta.json)
```

---

## 3. Format Manifest (`AI/dataset/manifest.csv`)

Setiap foto yang dimasukkan ke dalam folder `raw/` wajib didaftarkan satu per satu pada berkas `AI/dataset/manifest.csv`.

Format kolom:
```csv
filepath,label,group_id,source,license,contributor,session,background,notes
```

### Keterangan Kolom:
1. **`filepath`** (Wajib): Jalur relatif terhadap folder `AI/dataset/raw/`, misal: `nasi-kuning-samarinda/NK_001.jpg`.
2. **`label`** (Wajib): Harus persis salah satu dari 3 slug resmi: `nasi-kuning-samarinda`, `ayam-cincane`, atau `amplang-samarinda`. Folder dan label harus cocok.
3. **`group_id`** (Wajib): Pengenal objek fisik atau sesi pemotretan.
4. **`source`** (Wajib): Sumber foto (contoh: `"Dokumentasi Pribadi Anggota"`, `"Warung Acil Inun Samarinda"`).
5. **`license`** (Wajib): Kode lisensi resmi dari `config/licenses.json`:
   - `CC-BY-4.0`
   - `CC-BY-SA-4.0`
   - `CC-BY-NC-4.0`
   - `CC0-1.0`
   - `IZIN-PEMILIK` (wajib menyertakan bukti/rujukan izin pada kolom `notes`)
6. **`contributor`** (Dianjurkan): Nama/inisial kontributor foto (jangan memuat data pribadi sensitif).
7. **`session`** (Opsional): Informasi sesi pemotretan (misal: `"2026-11-23 Warung A"`). Dilarang menyertakan koordinat GPS detail.
8. **`background`** (Dianjurkan): Variasi latar (misal: `"piring putih"`, `"meja kayu"`, `"bungkus daun pisang"`). Minimal 2 variasi per kelas.
9. **`notes`** (Wajib untuk `IZIN-PEMILIK`): Keterangan izin atau rujukan narasumber.

---

## 4. Aturan Pencegahan Kebocoran Data (`group_id`)

> [!WARNING]
> Foto dari piring yang sama, sudut pandang berbeda, atau hidangan yang sama dalam satu sesi **HARUS MENGGUNAKAN `group_id` YANG SAMA**.

Pipeline grouped splitting (`make_splits.py`) menjamin bahwa seluruh foto dengan `group_id` yang sama akan masuk ke split yang sama (hanya Train, hanya Val, atau hanya Test). Hal ini mencegah overfitting dan evaluasi yang bias.

---

## 5. Kriteria Minimum Dataset (Sesuai Proposal)

1. **Jumlah Sampel**:
   - Total foto yang direkomendasikan: minimal 30–50 foto per kelas (total 90–150 foto).
   - Minimal berasal dari **≥ 5 grup berbeda** per kelas.
2. **Kriteria Test Set Independen**:
   - Test set harus memiliki **minimal 30 sampel independen secara keseluruhan**.
   - Setiap kelas pada test set harus memiliki **minimal 10 sampel independen**.
   - Skrip `make_splits.py` akan otomatis menolak (`exit code 1`) jika kriteria minimum ini belum terpenuhi.
3. **Format & Kualitas Foto**:
   - Format didukung: JPG, JPEG, PNG, WEBP.
   - Resolusi wajar (tidak buram, tidak rusak).
   - Seluruh metadata EXIF/GPS otomatis dibersihkan saat inferensi dan upload backend.

---

## 6. Alur Kerja Rekayasa Dataset

Jalankan perintah berikut menggunakan Python environment proyek (`.venv`):

```powershell
# 1. Audit manifest dan integritas foto (validasi lisensi, hash duplikasi, korelasi label vs folder)
.\.venv\Scripts\python.exe AI/scripts/audit_dataset.py

# 2. Pembuatan split data bebas kebocoran (Train, Val, Test)
.\.venv\Scripts\python.exe AI/scripts/make_splits.py

# 3. Pembuatan laporan dataset otomatis (DATASET_REPORT.md)
.\.venv\Scripts\python.exe AI/scripts/dataset_report.py
```

## 7. Data smoke test bukan data training produksi

Baris manifest dengan sumber `SINTETIS-SMOKE` hanya untuk menguji kabel pipeline; gambar tersebut bukan foto makanan.
Pipeline CNN/SVM legacy menolak checkpoint yang dilatih dengan data sintetis secara default. Service klasifikasi aktif
menggunakan Gemini Vision dan tidak memuat checkpoint lokal.

Untuk kandidat produksi, kumpulkan foto nyata berizin dan beragam untuk setiap kelas, jalankan audit dan split ulang,
lalu latih/evaluasi pada split yang sama. Transfer learning tersedia untuk ResNet18, MobileNetV3-Small, MobileNetV2,
dan EfficientNet-B0; bobot pretrained harus disediakan lokal beserta sumber dan lisensinya, tanpa unduhan otomatis.
Jangan mengganti checkpoint aktif sampai laporan test independen menunjukkan hasil yang layak.
