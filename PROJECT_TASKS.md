# PROJECT_TASKS

Legenda: [x] selesai & teruji · [~] ditulis, belum teruji · [ ] belum · [!] terblokir keputusan/data

## Fondasi
- [x] Audit workspace
- [x] Struktur repositori, `config/categories.json` (sementara), `config/licenses.json`, `.gitignore`
- [x] PROJECT_DECISIONS / ARCHITECTURE / STATUS / TASKS (awal)
- [ ] `.env.example`, README

## Blockchain
- [x] Kontrak ERC-721 + role + aturan keunikan/immutabilitas
- [x] ≥12 tes otomatis, coverage >80% (dicapai 100%)
- [x] Script deploy (lokal teruji sebagian lewat tes; jalankan `--network localhost` belum)
- [ ] Deploy lokal ke `hardhat node` + simpan ABI/alamat
- [!] Deploy Sepolia (butuh persetujuan eksplisit + akun latihan + RPC)

## Backend
- [~] config, db, models, security, images, ai_client
- [ ] Alembic migrasi awal, seed kategori/lisensi
- [ ] Router: auth, wallet-link, dishes, upload, AI, story, curation, publish, public, verify
- [ ] Layanan IPFS (local/kubo/pinata), metadata builder
- [ ] Layanan LLM (provider abstraction, guardrail, riwayat versi)
- [ ] Verifikasi transaksi via RPC (web3)
- [ ] Tes backend (alur sukses + 6 skenario integrasi)

## AI
- [ ] Struktur `AI/*`, manifest, audit dataset, split berbasis grup
- [ ] Preprocessing bersama
- [ ] CNN (train/val/checkpoint/inference)
- [ ] SVM (warna + GLCM)
- [ ] Evaluasi + eksperimen frozen vs fine-tuned — **[!] butuh dataset nyata**
- [ ] AI service FastAPI
- [ ] 10 skenario uji LLM (definisi + runner)

## Frontend
- [ ] Landing, galeri, detail, dashboard kreator/kurator, verifikasi, auth, wallet

## Pengujian & dokumentasi
- [ ] Template usability, TESTING_REPORT
- [ ] DATABASE_SCHEMA, API, AI, BLOCKCHAIN, IPFS docs
