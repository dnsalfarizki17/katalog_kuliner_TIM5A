# PROJECT_TASKS

## Legenda

| Simbol | Arti |
|--------|------|
| `[x]` | Selesai & teruji (lokal, bukan Antigravity sandbox) |
| `[~]` | Ditulis, teruji sebagian atau diuji dengan data/layanan tiruan saja |
| `[ ]` | Belum dikerjakan |
| `[!]` | Terblokir keputusan/data kelompok |
| `[?]` | Belum diverifikasi ulang di lingkungan baru |

---

## Fondasi

- [x] Audit workspace
- [x] Struktur repositori, `config/categories.json` (3 kategori final), `config/licenses.json`, `.gitignore`
- [x] `.env.example` (tanpa rahasia), README
- [x] PROJECT_DECISIONS / ARCHITECTURE / STATUS / TASKS

---

## Blockchain

- [x] Kontrak ERC-721 + role + aturan keunikan/immutabilitas
- [x] ≥12 tes otomatis (28 total: 20 di `KatalogKuliner.test.js` + 8 di `EvidenceTools.test.js`), coverage 100%
- [x] Script deploy (menolak non-lokal tanpa `CONFIRM_REAL_NETWORK_DEPLOY=yes`)
- [x] Deploy lokal ke `hardhat node` + simpan ABI/alamat (dipakai E2E)
- [x] `preflight-sepolia.js` (baca saja, konfigurasi tervalidasi)
- [x] `record-tx.js` (gasUsed, receipt, events)
- [!] Deploy Sepolia — butuh RPC + akun latihan + persetujuan eksplisit

---

## Backend

- [x] `config`, `db`, `models`, `security`, `images`, `ai_client`
- [x] Alembic migrasi awal (up/down/up diuji di SQLite), seed kategori/lisensi, seed DEMO berlabel
- [x] Router: `auth`, `wallet-link` (EIP-191), `dishes`, `upload`, `AI`, `story`, `curation`, `publish`, `public`, `verify` (38 endpoint)
- [x] Layanan IPFS (`local` / `kubo` / `pinata`)
- [x] Layanan LLM (provider abstraction, guardrail, riwayat versi)
- [x] Verifikasi transaksi via RPC (web3, read-only)
- [x] 56 tes backend (API flow, chain e2e lokal, ipfs providers mock, llm mock, llm providers mock)
- [ ] Uji migrasi pada PostgreSQL
- [~] Uji provider Kubo/Pinata (kode ada, hanya mock/tiruan diuji)

---

## AI

- [x] Struktur `AI/*`, `common.py`, `cnn.py`, `features.py`
- [x] `audit_dataset.py` (lisensi, path, label, hampir-duplikat, keragaman latar, `--manifest-only`)
- [x] Split berbasis grup (duplikat persis + hampir sama, grup lintas kelas)
- [x] `init_dataset.py`, `dataset_report.py`
- [x] Preprocessing bersama (statistik hanya dari train), `--norm imagenet`
- [x] CNN (train/val/checkpoint/inference), SVM (HSV + GLCM)
- [x] Evaluasi & eksperimen frozen vs fine-tuned (kode diuji dengan data SMOKE + bobot acak berlabel)
- [x] AI service FastAPI (503 tanpa model)
- [x] 10 skenario uji LLM (definisi + runner)
- [x] 20 tes AI (data sintetis SMOKE)
- [!] Dataset nyata (≥30 sampel uji, ≥10/kelas) — belum ada
- [x] Kategori hidangan final (3 kelas) disetujui (Nasi Kuning Samarinda, Ayam Cincane, Amplang Samarinda) — `config/categories.json` diperbarui (`provisional: false`)
- [!] Latih model nyata + angka evaluasi nyata — menunggu dataset + kategori final
- [!] Eksperimen terkontrol nyata (frozen vs fine-tuned) — menunggu dataset + bobot pralatih
- [!] Jalankan 10 skenario LLM ke LLM nyata — menunggu API key

---

## Frontend

- [x] Landing, galeri, detail, dashboard kreator/kurator, editor, verifikasi blockchain, auth + role, wallet
- [x] E2E browser 49/49 (alur sukses, kegagalan wallet, mobile, konsol bersih)
- [x] Wallet fail-closed saat chain ID/config/role tidak dapat diverifikasi; validasi chain dan akun sebelum mint
- [x] NFT MetaMask hanya ditawarkan pada wallet pemilik di jaringan yang sesuai; tidak memicu prompt pada wallet kurator untuk aset kreator
- [x] 7 tes wallet frontend + production build (audit 2026-11-24)
- [ ] Audit aksesibilitas otomatis (axe/Lighthouse)
- [ ] Uji dengan MetaMask asli

---

## Pengujian & Dokumentasi

- [x] Template usability (`docs/USABILITY_TEST_TEMPLATE.md`), TESTING_REPORT
- [x] DATABASE_SCHEMA, API, AI, BLOCKCHAIN, IPFS docs
- [x] TRACEABILITY_MATRIX.md (baru dibuat di sesi Antigravity)
- [x] SEPOLIA_PREFLIGHT_REPORT.md (baru dibuat di sesi Antigravity)
- [x] GROUP_REQUIREMENTS.md (baru dibuat di sesi Antigravity)
- [x] Script verifikasi lokal `scripts/verify_local.ps1` diaudit dan diperbaiki penanganan runtime-nya
- [x] Eksekusi verifikasi offline awal (log: `scripts/verify_result_20261120_210045.txt`)
- [!] Eksekusi uji usability (3 pengguna × 3 tugas)
- [!] Deployment Sepolia + transaksi mint nyata

---

## Git

- [x] 7 commit (sesi Claude). Riwayat utuh di Antigravity.
- [ ] Commit perubahan sesi Antigravity setelah verifikasi

---

Diperbarui: 2026-11-24 (audit workspace dan perbaikan wallet; status test saat ini di `TESTING_REPORT.md`)
