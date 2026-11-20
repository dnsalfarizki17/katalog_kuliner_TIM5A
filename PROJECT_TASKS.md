# PROJECT_TASKS

Legenda: [x] selesai & teruji · [~] ditulis, teruji sebagian · [ ] belum · [!] terblokir keputusan/data kelompok
_Diperbarui: 2026-11-20._

## Fondasi
- [x] Audit workspace
- [x] Struktur repositori, `config/categories.json` (sementara), `config/licenses.json`, `.gitignore`
- [x] PROJECT_DECISIONS / ARCHITECTURE / STATUS / TASKS
- [x] `.env.example` (tanpa rahasia), README

## Blockchain
- [x] Kontrak ERC-721 + role + aturan keunikan/immutabilitas
- [x] ≥12 tes otomatis (20), coverage >80% (100%)
- [x] Script deploy (diuji lewat E2E ke node Hardhat lokal)
- [x] Deploy lokal ke `hardhat node` + simpan ABI/alamat (dipakai E2E)
- [!] Deploy Sepolia — butuh RPC + akun latihan + persetujuan eksplisit

## Backend
- [x] config, db, models, security, images, ai_client
- [x] Alembic migrasi awal (up/down/up diuji di SQLite), seed kategori/lisensi, seed DEMO berlabel
- [x] Router: auth, wallet-link (EIP-191), dishes, upload, AI, story, curation, publish, public, verify
- [x] Layanan IPFS (local/kubo/pinata), metadata builder
- [x] Layanan LLM (provider abstraction, guardrail, riwayat versi)
- [x] Verifikasi transaksi via RPC (web3, read-only)
- [x] Tes backend: 24 lulus, termasuk alur chain nyata dan skenario kegagalan
- [ ] Uji migrasi pada PostgreSQL
- [ ] Uji provider Kubo / Pinata ke layanan nyata

## AI
- [x] Struktur `AI/*`, audit dataset, split berbasis grup (duplikat persis + hampir sama)
- [x] Preprocessing bersama (statistik hanya dari train)
- [x] CNN (train/val/checkpoint/inference), SVM (HSV + GLCM)
- [x] Evaluasi & eksperimen frozen vs fine-tuned — **kode teruji pada data sintetis SMOKE**
- [x] AI service FastAPI (503 tanpa model)
- [x] 10 skenario uji LLM (definisi + runner)
- [!] Dataset nyata (≥30 sampel uji, ≥10/kelas) — belum ada
- [!] Latih model nyata + angka evaluasi nyata — menunggu dataset
- [!] Eksperimen terkontrol nyata (frozen vs fine-tuned) — menunggu dataset + bobot pralatih
- [!] Jalankan 10 skenario LLM ke LLM nyata — menunggu API key

## Frontend
- [x] Landing, galeri, detail, dashboard kreator/kurator, editor, verifikasi blockchain, auth + role, wallet
- [x] E2E browser 49/49 (alur sukses, kegagalan wallet, mobile, konsol bersih)
- [ ] Audit aksesibilitas otomatis (axe/Lighthouse)
- [ ] Uji dengan MetaMask asli

## Pengujian & dokumentasi
- [x] Template usability (`docs/USABILITY_TEST_TEMPLATE.md`), TESTING_REPORT
- [x] DATABASE_SCHEMA, API, AI, BLOCKCHAIN, IPFS docs
- [!] Eksekusi uji usability (3 pengguna × 3 tugas)

## Git
- [x] 5 commit awal; sisa pekerjaan dikomit pada sesi ini (lihat `git log`)
