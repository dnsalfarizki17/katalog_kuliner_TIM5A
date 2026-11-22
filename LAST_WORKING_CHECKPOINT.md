# LAST WORKING CHECKPOINT

**Waktu Verifikasi:** 2026-11-22 21:00 WIB / 21:00:00+08:00  
**Environment:** Windows (PowerShell)  
- Git: 2.56.0.windows.4  
- Node.js: v26.13.1  
- npm: 11.20.0  
- Python: 3.11.9 (.venv aktif)  
**Branch:** `master` (HEAD: `5ebc730`)

---

## 1. Ringkasan Status Verifikasi Aktual (100% Teruji di Lingkungan Lokal)

Seluruh suite pengujian otomatis telah dieksekusi secara nyata dengan 3 kategori kuliner resmi (`nasi-kuning-samarinda`, `ayam-cincane`, `amplang-samarinda`) dan berhasil lulus 100% di mesin lokal:

| Test Suite | Target | Status | Hasil | Waktu Eksekusi |
|---|---|---|---|---|
| **Smart Contract** | `blockchain/contracts/KatalogKuliner.sol` | ✅ LULUS | **28/28 passing**, **100% Code Coverage** (Stmts: 100%, Branch: 100%, Funcs: 100%, Lines: 100%) | ~1.5s |
| **Backend API** | `backend/tests/` | ✅ LULUS | **56/56 passing** (Router, auth, curation state machine, IPFS provider mock, LLM provider mock, chain E2E dengan 3 kategori resmi) | 60.72s |
| **AI Pipeline** | `AI/tests/` | ✅ LULUS | **20/20 passing** (CNN, SVM HSV+GLCM, split group, metrics, service fallback, audit dataset dengan 3 kategori resmi — data sintetis SMOKE) | 107.04s |
| **Frontend Build** | `frontend/` | ✅ LULUS | **Vite build sukses** (195 modules transformed, 0 error) | 1.16s |
| **E2E Browser (Playwright)** | `e2e/run_e2e.py` | ✅ LULUS | **49/49 skenario lulus** (Alur Pengunjung, Kreator, Kurator, Mint Token on-chain Hardhat #1, Verifikasi Publik, 3 Skenario Kegagalan Wallet, Mobile Viewport 390x800, 0 Error Konsol JS dengan nama kategori resmi) | ~110s |

---

## 2. Kategori Kuliner Resmi (Telah Dikunci)

Status `provisional` pada `config/categories.json` telah diatur ke `false`.

| Class ID | Nama Kategori Resmi | Label Slug | Direktori Dataset |
|---|---|---|---|
| **0** | **Nasi Kuning Samarinda** | `nasi-kuning-samarinda` | `AI/dataset/raw/nasi-kuning-samarinda/` |
| **1** | **Ayam Cincane** | `ayam-cincane` | `AI/dataset/raw/ayam-cincane/` |
| **2** | **Amplang Samarinda** | `amplang-samarinda` | `AI/dataset/raw/amplang-samarinda/` |

---

## 3. Infrastruktur Rekayasa Dataset yang Siap Digunakan

1. **Direktori Dataset Bersih**:
   - `AI/dataset/raw/nasi-kuning-samarinda/` (siap menerima foto)
   - `AI/dataset/raw/ayam-cincane/` (siap menerima foto)
   - `AI/dataset/raw/amplang-samarinda/` (siap menerima foto)
   - `AI/dataset/processed/`
   - `AI/dataset/splits/`
2. **Template & Spesifikasi Manifest**:
   - `AI/dataset/manifest.csv` (header siap diisi)
   - `AI/dataset/MANIFEST_SPEC.md` & `AI/dataset/README.md`
3. **Peralatan Validasi & Audit**:
   - `AI/scripts/audit_dataset.py` (memeriksa format file, duplikasi hash & dHash, validitas label, korelasi label vs folder, lisensi, dan grup)
   - `AI/scripts/make_splits.py` (split berbasis grup train/val/test, isolasi test set ≥30 sampel & ≥10/kelas tanpa data leakage)
   - `AI/scripts/dataset_report.py` (menghasilkan `DATASET_REPORT.md` dan `dataset_report.json` secara otomatis dan jujur melaporkan status dataset aktual)

---

## 4. Komponen yang Menunggu Data Eksternal (Blocked)

Sesuai prinsip kejujuran akademik:
1. **Pengisian Foto Kuliner Nyata**: Menunggu anggota kelompok memasukkan foto asli ke folder `raw/<slug>/` dan mengisi `manifest.csv`.
2. **Penyedia LLM Nyata**: Membutuhkan `LLM_API_KEY` (Gemini/OpenAI) di `.env` untuk menjalankan 10 skenario penulisan narasi.
3. **IPFS Pinning Publik**: Membutuhkan JWT Pinata atau node Kubo untuk pinning publik.
4. **Deployment Sepolia**: Memerlukan RPC URL Sepolia, akun deployer berfaucet, dan persetujuan formal kelompok (`CONFIRM_REAL_NETWORK_DEPLOY=yes`).
5. **Uji Usability**: Template pengujian telah siap (`docs/USABILITY_TEST_TEMPLATE.md`), menunggu pelaksanaan dengan 3 responden manusia.
