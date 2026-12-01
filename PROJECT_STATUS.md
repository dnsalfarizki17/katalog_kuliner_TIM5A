# PROJECT_STATUS

_Baseline lokal sebelumnya: 2026-11-22. Audit sesi ini: 2026-11-24; backend dan sebagian tes AI belum dapat direproduksi karena dependensi tidak tersedia pada interpreter aktif._

## Audit Lanjutan (2026-11-24)

- Workspace memiliki frontend React/Vite, backend FastAPI, layanan AI, kontrak ERC-721/AccessControl, ABI, skrip deploy/preflight, dan dokumentasi. Kategori resmi sudah final (`provisional: false`).
- Kontrak: **28/28 tes lulus** pada Hardhat lokal. Frontend: **7/7 tes wallet baru lulus** dan Vite build sukses.
- Backend: belum dapat dijalankan; interpreter proyek tidak memiliki `fastapi`.
- AI: **11 lulus, 3 gagal, 6 error**; tes CNN/evaluasi terhambat karena `torch` tidak tersedia. Ini bukan bukti regresi pipeline.
- `.env` diperiksa hanya berdasarkan nama variabel dan status kosong/terisi, tanpa membaca nilai secret. RPC Sepolia, deployer, LLM, dan Pinata belum tersedia. Tidak ada koneksi atau transaksi Sepolia dilakukan.
- MetaMask asli, pinning publik IPFS, dataset kuliner nyata, dan hasil AI/LLM nyata tetap belum terverifikasi.
- Perbaikan wallet sesi ini: kegagalan membaca chain ID tidak lagi diasumsikan sebagai Hardhat lokal; perpindahan chain diverifikasi; mint dihentikan jika pemeriksaan role gagal; private key Hardhat statis dihapus dari frontend; NFT tidak lagi dicoba sebagai ERC-20.

---

## Ringkasan Eksekutif

Aplikasi terpadu (kontrak ERC-721, backend FastAPI, AI service, frontend React, integrasi IPFS, verifikasi transaksi) **sudah berjalan end-to-end pada jaringan Hardhat lokal** dan lulus semua pengujian otomatis di lingkungan Windows:
- **Smart Contract:** 28/28 tests passing, 100% Code Coverage (stmt/branch/func/line).
- **Backend API:** 56/56 tests passing.
- **AI Pipeline:** 20/20 tests passing (SMOKE synthetic data).
- **Frontend Build:** Vite build sukses (195 modules).
- **E2E Playwright:** 49/49 skenario passing (full stack nyata: Hardhat lokal 31337 + kontrak ter-deploy + backend FastAPI + AI service mock fallback + Vite preview).

Catatan: angka di atas adalah baseline checkpoint 22 November, bukan hasil eksekusi sesi ini. Hasil pengujian ulang terbaru dicatat pada bagian **Audit Lanjutan** di atas.

**HEAD:** `5ebc730` · **Branch:** `master` · **File terlacak Git:** 111 · **Total commit:** 7

Yang **belum ada dan tidak boleh dianggap ada:** dataset foto nyata, model CNN/SVM terlatih dengan data nyata, angka evaluasi AI dari data nyata, run LLM ke provider nyata, deployment Sepolia, uji MetaMask asli, uji usability dengan responden manusia. Semuanya terblokir keputusan/data dari kelompok.

---

## Status per Komponen

| # | Komponen | Status | Catatan Bukti |
|---|---|---|---|
| 1 | **Smart Contract** `KatalogKuliner.sol` + `EvidenceTools` | ✅ Verified on Windows | 28/28 (20+8), coverage 100% stmt/branch/func/line. Gas lokal Hardhat: mint ≈269.463, transfer ≈55.662. Terverifikasi 2026-11-22. |
| 2 | **Script deploy Sepolia** (preflight, deploy, record-tx) | ⚠️ Implemented | Kode siap; skrip menolak non-lokal tanpa `CONFIRM_REAL_NETWORK_DEPLOY=yes`. **Belum pernah di-deploy ke Sepolia.** |
| 3 | **Backend FastAPI** (38 endpoint, auth+role, upload, IPFS, LLM, verifikasi chain, Alembic, seed DEMO) | ✅ Verified on Windows | 56/56 passing (Router, auth, curation state machine, IPFS providers mock, LLM providers mock, chain E2E). Database: SQLite. Terverifikasi 2026-11-22. |
| 4 | **AI Pipeline** (audit dataset, split, CNN, SVM HSV+GLCM, evaluasi, eksperimen frozen/finetune, service) | 🟡 Implemented + SMOKE Verified | 20/20 tes dengan **data sintetis geometri (SMOKE)**. Terverifikasi 2026-11-22. Tidak ada angka accuracy/F1 dari data kuliner nyata. |
| 5 | **LLM** (abstraksi provider, guardrail, 10 skenario, riwayat versi narasi) | 🟡 Implemented | Kode + definisi skenario selesai. **Belum pernah dijalankan ke LLM nyata / API key nyata.** Guardrail diuji dengan mock. |
| 6 | **IPFS Service** (local/kubo/pinata) | 🟡 Implemented + Unit Tested | `local` diuji. Kubo & Pinata hanya mock HTTP tiruan — belum diuji ke layanan nyata. |
| 7 | **Frontend React** (landing, galeri, detail, verifikasi, auth, dashboard kreator/kurator, editor, integrasi MetaMask) | ✅ Verified on Windows | `npm run build` sukses. Integrasi MetaMask Navbar, WalletContext, on-chain role checks, dan multi-network (31337 & 11155111). E2E lokal yang dilaporkan checkpoint: 49/49; MetaMask asli belum diuji. |
| 8 | **E2E Browser** (Playwright, stack nyata lokal, wallet shim EIP-1193 ke akun Hardhat terbuka) | ✅ Verified on Windows | Checkpoint terakhir melaporkan 49/49 skenario lulus — jaringan Hardhat lokal dengan wallet shim, bukan MetaMask asli. |
| 9 | **Dokumentasi teknis** (DATABASE_SCHEMA, API, AI, BLOCKCHAIN, IPFS, TRACEABILITY_MATRIX, SEPOLIA_PREFLIGHT_REPORT, GROUP_REQUIREMENTS) | ✅ Implemented | Semua file ada di repo. |
| 10 | **Template usability** (`docs/USABILITY_TEST_TEMPLATE.md`) | ✅ Implemented | Template ada. **Eksekusi uji usability belum dilakukan.** |

### Keterangan Status

| Simbol | Kategori | Arti |
|---|---|---|
| ✅ | **Locally Tested** | Tes dijalankan di lingkungan dev lokal (bukan Antigravity sandbox) |
| 🟡 | **Implemented** | Kode ada, belum ada tes ke layanan/data nyata |
| ⚠️ | **Implemented (Blocked)** | Kode siap, menunggu keputusan/akses eksternal |
| ❌ | **Externally Tested** | Belum ada — tidak ada uji ke layanan luar sejauh ini |
| ❌ | **Verified with Real Data** | Belum ada — tidak ada data kuliner nyata dipakai |

---

## Masalah Terbuka

| # | Masalah | Dampak |
|---|---|---|
| 1 | **Tidak ada dataset & model nyata** | Tidak ada accuracy/precision/recall/F1/confusion matrix nyata. Pipeline hanya terbukti pada data sintetis SMOKE. |
| 2 | ~~**Kategori hidangan masih sementara**~~ | **SELESAI (22 Nov 2026)**: Disetujui 3 kelas: Class 0: Nasi Kuning Samarinda, Class 1: Ayam Cincane, Class 2: Amplang Samarinda (`provisional: false`). |
| 3 | **LLM belum run dengan API key nyata** | 10 skenario belum punya hasil nyata. Guardrail topik terlarang berbasis heuristik kata kunci. |
| 4 | **Belum ada deployment Sepolia** | Tidak ada hash transaksi testnet. Semua bukti on-chain hanya Hardhat lokal (chainId 31337). |
| 5 | **MetaMask asli belum diuji** | E2E memakai wallet shim; kunci tidak ada di kode. Alur signing asli belum divalidasi. |
| 6 | **Migrasi/ORM hanya diuji pada SQLite** | Perilaku pada PostgreSQL (tipe data, constraint) belum diverifikasi. |
| 7 | **IPFS Kubo/Pinata belum diuji ke layanan nyata** | Provider `local` bukan pinning publik (hanya DEV). Konten tidak dapat diakses publik. |
| 8 | **Uji usability belum dilaksanakan** | 3 pengguna × 3 tugas sesuai template belum dilakukan. Audit aksesibilitas (axe/Lighthouse) juga belum. |
| 9 | **JWT disimpan di localStorage** | Risiko XSS dicatat. Alternatif cookie `httpOnly` belum dibuat. |

---

## Terblokir — Menunggu Kelompok

Item berikut **tidak dapat dilanjutkan** tanpa keputusan atau sumber daya dari kelompok:

| Item yang Dibutuhkan | Siapa/Apa |
|---|---|
| ~~**3 kategori hidangan final**~~ | **SELESAI (22 Nov 2026)**: Disetujui pengguna proyek (Nasi Kuning, Ayam Cincane, Amplang). |
| **Dataset berizin & terkelompok** (manifest, label, lisensi) | Kelompok |
| **Bobot pralatih CNN** (atau akses mesin berinternet ke `pytorch.org`/`huggingface.co`) | Kelompok |
| **Penyedia LLM + API key** (OpenAI / Gemini / lokal) | Kelompok |
| **Layanan pinning IPFS** (Kubo node atau akun Pinata) | Kelompok |
| **RPC Sepolia + akun latihan + persetujuan eksplisit deploy** | Kelompok |
| **3 relawan usability** | Kelompok |

---

## Pekerjaan Berikutnya (Urutan Prioritas)

1. **Dataset nyata** → audit dataset berizin, buat split tanpa leakage, latih CNN/SVM, lalu evaluasi test set sekali; jangan menyebut SMOKE sebagai hasil nyata.
2. **Backend dependencies** → siapkan environment dari `backend/requirements.txt`, lalu ulangi pytest backend.
3. **PyTorch** → siapkan dependency AI dari `AI/requirements.txt`, lalu ulangi seluruh tes AI.
4. **LLM nyata** → setelah provider dan API key disetujui kelompok, jalankan 10 skenario dan catat hasil.
5. **Sepolia + MetaMask** → setelah RPC, wallet latihan, dan persetujuan eksplisit tersedia, jalankan preflight; deploy dan uji mint/MetaMask secara manual. Belum dilakukan.
6. **IPFS nyata** → uji provider Kubo/Pinata dengan layanan nyata.
7. **PostgreSQL, aksesibilitas, usability** → jalankan migrasi, axe/Lighthouse, dan sesi dengan 3 relawan.
8. **Verifikasi penuh dan commit** → setelah tes lingkungan lengkap lulus, tinjau perubahan sebelum commit.

---

## Perintah Verifikasi (Dapat Direproduksi di Mesin Lokal)

```bash
# Smart Contract
cd blockchain && npx hardhat test && npx hardhat coverage

# Backend
source .venv/bin/activate
cd backend && python -m pytest -q        # 56/56

# AI
cd AI && python -m pytest -q             # 20/20 (data SMOKE)

# Frontend
cd frontend && npm run build

# E2E (butuh node Hardhat berjalan & server backend/frontend aktif)
cd e2e && ../.venv/bin/python run_e2e.py  # 49/49
```

> **Catatan lingkungan Antigravity:** Node.js, Python, dan Git tidak tersedia di PATH sandbox Antigravity. Perintah di atas hanya dapat dijalankan di mesin lokal pengguna.

---

## Riwayat Pembaruan

| Tanggal | Pembaruan |
|---|---|
| 2026-11-20 (sesi Claude) | Versi pertama; tes 24/24 backend, 11/11 AI, 49/49 E2E |
| 2026-11-20 (sesi Antigravity 1) | Diperbarui: tes backend 56/56 (tambah 32 tes), AI 20/20, smart contract 28/28; HEAD = 5ebc730; kategori status distandarisasi; masalah terbuka dan blokir kelompok diperluas |
| 2026-11-20 (sesi Antigravity 2) | Audit script verifikasi lokal `scripts/verify_local.ps1`, perbaikan error penanganan runtime Windows Store execution alias, eksekusi verifikasi offline pertama (3 OK, 3 FAIL runtime, 8 WARN skipped dependencies). Bukti log: `scripts/verify_result_20261120_210045.txt`. |

---

## LAST WORKING CHECKPOINT (Sesi Antigravity 2 — 2026-11-20)

- **Tahap Selesai:** Audit workspace & Git (.git utuh 7 commit, HEAD 5ebc730), audit dokumentasi, audit script `verify_local.ps1`, perbaikan error terminating pada `verify_local.ps1`, eksekusi verifikasi lokal.
- **File Diubah:** `scripts/verify_local.ps1` (perbaikan defensive try/catch runtime execution alias), dokumentasi status/tasks/decisions.
- **Deteksi Runtime Host:**
  - Git: Tidak ditemukan di PATH host Windows (direktori `.git` ada di workspace, commit utuh).
  - Node.js / npm: Tidak ditemukan di PATH host Windows.
  - Python: Ditemukan alias Microsoft Store (`C:\Users\MSI-GAMING\AppData\Local\Microsoft\WindowsApps\python.exe`), namun OS melaporkan `The file cannot be accessed by the system` (masalah permission/alias Store). Paket winget standar: `Python.Python.3.11`, `OpenJS.NodeJS.LTS`, `Git.Git`.
- **Dependency Terpasang:** Belum dipasang (`blockchain/node_modules`, `frontend/node_modules`, dan `.venv` belum ada di workspace). Lockfiles (`package-lock.json`) utuh. Menunggu persetujuan pengguna untuk instalasi runtime & dependency.
- **Hasil Pengujian Lokal:**
  - Secret scanning: 3/3 OK (.env tidak ter-commit, .gitignore aman, 0 credential hardcoded).
  - Contract / Backend / AI / Frontend: Dilewati (Skipped) karena runtime dan node_modules/.venv belum tersedia.
- **Masalah Diperbaiki:** Mengatasi script crash di `scripts/verify_local.ps1` akibat unhandled terminating error saat mengecek versi executable alias WindowsApps.
- **Menunggu Pengguna / Kelompok:**
  1. Persetujuan instalasi runtime (Git, Node.js LTS, Python 3.11 standar) dan dependency (`npm ci`, `pip install`).
  2. Keputusan 3 kategori kuliner final, dataset manifest & foto asli.
  3. Konfigurasi Sepolia RPC & akun latihan (preflight 3 OK, 4 WARN, 3 FAIL).
