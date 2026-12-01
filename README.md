# Katalog Pengetahuan Kuliner Lokal Terpadu

Kelompok 7, Tema P7 (AI + Blockchain) — D4 Teknik Informatika Multimedia, Politeknik Negeri Samarinda. Spesifikasi: proposal kelompok (`Proposal_Kelompok_7_...docx`).

Galeri multimedia dan katalog pengetahuan kuliner: kreator mengajukan foto dan fakta bersumber; Gemini Vision menyarankan identifikasi makanan dan kategori, LLM (opsional) menyusun draf cerita dari fakta katalog; kurator memeriksa; berkas dan metadata disimpan ke IPFS; wallet kurator menandatangani mint ERC-721 ke alamat kreator; pengunjung memverifikasi lewat halaman bukti. **Bukan** marketplace, aplikasi resep, chatbot bebas, atau sistem pembayaran.

> **Status:** aplikasi berjalan end-to-end pada jaringan **Hardhat lokal**. Deteksi memakai Gemini `gemini-2.5-flash`; pemanggilan nyata belum diuji karena `GEMINI_API_KEY` belum dikonfigurasi. Pipeline CNN/SVM tetap tersedia untuk eksperimen tetapi tidak dimuat oleh service inference. Tiga kategori kuliner sudah final (`provisional: false`), tetapi deployment Sepolia, LLM terkonfigurasi, pinning IPFS publik, maupun uji MetaMask asli/usability belum dilakukan. Lihat `PROJECT_STATUS.md` dan `TESTING_REPORT.md`.

## Struktur
`AI/` dataset, skrip, model, evaluasi, `service/` · `backend/` FastAPI + Alembic · `blockchain/` Hardhat + kontrak · `frontend/` React + Vite · `config/` tiga kategori final dan lisensi · `e2e/` uji browser · `docs/`. Dokumen: `ARCHITECTURE`, `DATABASE_SCHEMA`, `API_DOCUMENTATION`, `AI_DOCUMENTATION`, `BLOCKCHAIN_DOCUMENTATION`, `IPFS_DOCUMENTATION`, `TESTING_REPORT`, `PROJECT_*`.

## Fitur
Landing, galeri (cari, filter, paginasi), detail dengan rantai bukti, verifikasi blockchain, login/logout dengan peran kreator/kurator/pengunjung, dashboard kreator (form, upload, klasifikasi AI, koreksi kategori, draf LLM berversi, riwayat), dashboard kurator (antrean, tinjau, setujui/revisi/tolak, penerbitan token), wallet via tanda tangan pesan.

## Persyaratan
Python ≥3.11 (diuji 3.13), Node ≥20 (diuji 22), npm. Untuk klasifikasi foto, siapkan `GEMINI_API_KEY` (key `AQ.` untuk Vertex AI Express Mode atau `AIza...` untuk Gemini API). Opsional: MetaMask, node IPFS Kubo, PostgreSQL, API key LLM. PyTorch CPU hanya diperlukan untuk eksperimen pipeline CNN/SVM lama.

## Instalasi
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt -r AI/requirements.txt     # torch dari PyPI cukup besar (paket CUDA ikut terpasang)
(cd blockchain && npm install)
(cd frontend && npm install)
cp .env.example .env     # lalu isi JWT_SECRET dan variabel lain
```

## Menjalankan (lokal)
```bash
# 1. Blockchain lokal + deploy kontrak (terminal A, lalu B)
cd blockchain && npx hardhat node
cd blockchain && npx hardhat run scripts/deploy.js --network localhost     # tulis alamat ke .env: CONTRACT_ADDRESS
# 2. Backend
cd backend && alembic upgrade head
python -m app.cli create-curator --email kurator@contoh.id --name "Kurator" --password '...'
python -m app.cli seed-demo        # opsional: 6 entri berlabel DEMO
uvicorn app.main:app --port 8000
# 3. AI service (isi GEMINI_API_KEY di .env; tanpa key, health berstatus not_configured)
uvicorn service.app:app --app-dir AI --port 8100
# 4. Frontend
cd frontend && npm run dev          # http://localhost:5173 (proksi /api -> :8000)
```
Pada MetaMask, tambahkan jaringan lokal `http://127.0.0.1:8545` (chainId 31337). Kurator menghubungkan akun yang memegang `CURATOR_ROLE` (secara bawaan akun deployer); kreator menghubungkan akun lain.

## Pengujian
```bash
(cd blockchain && npx hardhat test && npx hardhat coverage)
(cd backend && ../.venv/bin/python -m pytest tests)
.venv/bin/python -m pytest AI/tests
(cd frontend && npm run build) && (cd e2e && ../.venv/bin/python run_e2e.py)    # menjalankan seluruh stack sementara
```

## Pipeline AI (setelah dataset tersedia)
Lihat `AI_DOCUMENTATION.md`: `audit_dataset.py` -> `make_splits.py` -> `train_svm.py` / `train_cnn.py` / `run_experiment.py` -> `evaluate.py`; kategori final ditetapkan di `config/categories.json` lebih dulu.

## Deployment Sepolia
Belum dilakukan. Langkah, variabel `.env`, dan pengaman ada di `BLOCKCHAIN_DOCUMENTATION.md`. Tidak ada private key di backend/frontend; transaksi aplikasi ditandatangani MetaMask.

## Keamanan singkat
Otorisasi ditegakkan di backend (JWT, peran dibaca dari DB) dan di kontrak (`AccessControl`); `.env` di-gitignore; EXIF foto dibuang; token JWT disimpan di localStorage (risiko XSS; masa berlaku 8 jam) — pertimbangkan cookie httpOnly untuk produksi; CORS dibatasi; tidak ada data sensitif ke chain/IPFS.
