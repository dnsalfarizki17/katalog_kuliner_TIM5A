# PROJECT_STATUS

_Diperbarui: 2026-11-20. Semua angka di bawah berasal dari eksekusi nyata pada sesi ini (bukan salinan dari catatan lama)._

## Ringkasan satu paragraf
Aplikasi terpadu (kontrak ERC-721, backend FastAPI, AI service, frontend React, integrasi IPFS, verifikasi transaksi) **sudah berjalan end-to-end pada jaringan Hardhat lokal** dan lulus semua pengujian otomatis. Yang **belum ada dan tidak boleh dianggap ada**: dataset foto nyata, model CNN/SVM terlatih, angka evaluasi AI, run LLM nyata, deployment Sepolia, uji dengan MetaMask asli, uji usability. Semuanya terblokir keputusan/data dari kelompok (lihat "Terblokir").

## Hasil audit workspace (awal proyek, tetap berlaku)
- Workspace awal kosong: tidak ada dataset, notebook, checkpoint, kontrak, ABI. Hanya proposal (.docx) dan master prompt.
- Lingkungan: Python 3.13, Node 22; tanpa PostgreSQL, tanpa Docker, 2 CPU / 7 GB RAM, tanpa GPU.
- Jaringan keluar dibatasi allowlist (PyPI/npm/GitHub ok; `pytorch.org`, `huggingface.co`, `binaries.soliditylang.org`, RPC Sepolia tidak dapat dijangkau). Konsekuensi: tidak ada bobot pralatih, tidak ada unduhan dataset, tidak ada deployment/transaksi testnet dari workspace ini.

## Status per komponen

| Komponen | Status | Bukti (dijalankan 2026-11-20) |
|---|---|---|
| Smart contract `KatalogKuliner.sol` | **Selesai & teruji (lokal)** | `npx hardhat test` 20/20; `hardhat coverage` 100% stmt/branch/func/line. Gas lokal: mint 266.181, transfer 55.121 |
| Deploy script + konfigurasi Sepolia | Kode siap; **Sepolia belum di-deploy** | Skrip menolak jaringan non-lokal tanpa `CONFIRM_REAL_NETWORK_DEPLOY=yes` |
| Backend FastAPI (38 endpoint, auth+role, upload tersanitasi, IPFS, LLM, verifikasi chain, Alembic, seed DEMO) | **Selesai & teruji (SQLite)** | `pytest` backend 24/24 (termasuk alur chain nyata ke node Hardhat lokal) |
| AI pipeline (audit dataset, split berbasis grup, CNN, SVM HSV+GLCM, evaluasi, eksperimen, service) | **Kode selesai & teruji dengan data sintetis berlabel SMOKE** | `pytest` AI 11/11. **Tidak ada model/angka evaluasi nyata** |
| LLM (abstraksi provider, guardrail, versi narasi, 10 skenario) | Kode + definisi skenario selesai; **belum pernah dijalankan ke LLM nyata** | Jalur "tidak dikonfigurasi", guardrail dan penolakan teruji di backend (`test_llm.py`) |
| Frontend (landing, galeri, detail, verifikasi, auth, dashboard kreator/kurator, editor, wallet) | **Selesai & teruji** | `npm run build` sukses; E2E browser 49/49 |
| E2E browser (Playwright, stack nyata lokal, wallet = shim EIP-1193 ke akun terbuka Hardhat) | **Lulus 49/49** | `e2e/run_e2e.py`; termasuk tolak transaksi, jaringan salah, wallet terputus, mobile tanpa scroll horizontal, tanpa error konsol |
| Dokumentasi | Lengkap (lihat daftar di bawah) | — |

## File yang berubah/ditambahkan sejak commit terakhir (55ad343)
Ditambahkan: `.env.example`, `README.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `AI_DOCUMENTATION.md`, `BLOCKCHAIN_DOCUMENTATION.md`, `IPFS_DOCUMENTATION.md`, `TESTING_REPORT.md`, `docs/USABILITY_TEST_TEMPLATE.md`, `e2e/run_e2e.py`, `AI/evaluation/llm_scenarios.json`, `AI/scripts/run_llm_scenarios.py`.
Diubah: `.gitignore`, `frontend/src/pages/CuratorReview.jsx` (label riwayat review, notice tidak ganda), `frontend/src/pages/Landing.jsx` (hero tanpa pemenggalan tanda hubung), `frontend/src/styles.css` (perataan panel), `PROJECT_STATUS.md`, `PROJECT_TASKS.md`, `PROJECT_DECISIONS.md`, `ARCHITECTURE.md`.

## Perintah verifikasi (reproducible)
```
(cd blockchain && npx hardhat test && npx hardhat coverage)
source .venv/bin/activate
(cd backend && python -m pytest -q)
(cd AI && python -m pytest -q)            # ± 100 detik
(cd frontend && npm run build)
(cd e2e && ../.venv/bin/python run_e2e.py)
```

## Masalah yang masih tersisa (jujur)
1. **Tidak ada dataset & model nyata** → tidak ada accuracy/precision/recall/F1/confusion matrix nyata, tidak ada eksperimen frozen vs fine-tuned nyata. Pipeline hanya terbukti pada data sintetis SMOKE.
2. Kategori hidangan masih **sementara** (`config/categories.json`, `provisional: true`).
3. LLM belum pernah dijalankan dengan API key; 10 skenario belum punya hasil nyata. Guardrail topik terlarang berbasis kata kunci (heuristik, bukan jaminan).
4. Belum ada deployment Sepolia, belum ada hash transaksi testnet. Semua bukti on-chain saat ini hanya jaringan Hardhat lokal (chainId 31337).
5. MetaMask asli belum diuji (E2E memakai shim wallet; kunci tidak ada di kode).
6. Migrasi/ORM hanya diuji pada SQLite; PostgreSQL belum diuji.
7. Provider IPFS `kubo` dan `pinata` belum diuji ke layanan nyata; `local` bukan pinning publik (DEV).
8. Uji usability (3 pengguna × 3 tugas) belum dilakukan; hanya template. Audit aksesibilitas otomatis (axe/Lighthouse) belum dijalankan.
9. JWT disimpan di localStorage (risiko XSS dicatat; alternatif cookie httpOnly belum dibuat).

## Terblokir keputusan/data kelompok
Tiga kategori final · dataset berizin dan berkelompok (manifest) · bobot pralatih (atau latih di mesin berinternet) · penyedia LLM + API key · layanan pinning IPFS · RPC Sepolia + akun latihan + persetujuan eksplisit deploy · 3 relawan usability.

## Pekerjaan berikutnya (urutan)
1. Terima keputusan kategori → perbarui `config/categories.json`, hapus penanda sementara.
2. Terima dataset → `AI/scripts/audit_dataset.py` → `make_splits.py` → `train_cnn.py` / `train_svm.py` → `evaluate.py` (test hanya sekali) → `run_experiment.py`; isi `AI_DOCUMENTATION.md` dengan angka nyata.
3. Set API key LLM via env → `AI/scripts/run_llm_scenarios.py` → catat hasil nyata 10 skenario.
4. Dengan persetujuan eksplisit: deploy Sepolia, uji MetaMask asli, catat tx hash nyata.
5. Jalankan uji usability dengan template; uji PostgreSQL, Kubo/Pinata.
