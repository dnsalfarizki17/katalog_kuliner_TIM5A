# Katalog Kuliner Lokal Terpadu Berbasis AI & Blockchain

Kelompok 7, Tema P7 — Mata Kuliah Proyek Terpadu AI & Blockchain, Kelas TIM5A  
Program Studi D4 Teknik Informatika Multimedia, Politeknik Negeri Samarinda  
Tahun 2026

Sistem katalog pengetahuan kuliner lokal: kreator mengajukan foto dan fakta bersumber; AI (Gemini Vision / CNN MobileNetV2 / SVM) menyarankan identifikasi makanan dan kategori, kurator memeriksa, berkas dan metadata disimpan ke IPFS, dan wallet kurator menandatangani mint ERC-721 ke alamat kreator; pengunjung memverifikasi keaslian lewat halaman bukti on-chain. **Bukan** marketplace, aplikasi resep, chatbot bebas, atau sistem pembayaran.

> **Status:** aplikasi berjalan end-to-end. Smart contract `KatalogKuliner` terdeploy di **Ethereum Sepolia Testnet** (`chainId: 11155111`). Pipeline CNN/SVM dan AI Service tersedia untuk klasifikasi foto kuliner 3 kategori final (`nasi-kuning-samarinda`, `ayam-cincane`, `amplang-samarinda`). Deteksi utama memakai Gemini `gemini-2.5-flash`; pemanggilan nyata memerlukan `GEMINI_API_KEY`. Lihat `PROJECT_STATUS.md` dan `TESTING_REPORT.md`.

---

## Identitas Tim Aktif (Kelompok 7)

| Nama | NIM | Peran |
|------|-----|-------|
| Muhammad Zaky Firdaus | 246651001 | Lead AI & Dataset |
| La Ode Bistio Evandry | 246651020 | AI Service & Quality Assurance |
| Dennis Alfarizki Amrullah | 246651022 | Full-Stack Web & Blockchain |

*NIM 246651009 tidak terdaftar sebagai anggota aktif.*

---

## Dokumen Laporan (folder `docs/`)

- `Laporan_Final_Kelompok7_KatalogKuliner.docx` — Laporan final proyek formal (`.docx`)
- `Laporan_Final_Kelompok7_KatalogKuliner.pdf` — Versi PDF laporan final
- `Gambar3.1_Alur_Kurasi_AI.png` — Bukti modul AI & kurasi web
- `Gambar3.2_Detail_NFT_Modal.png` — Bukti antarmuka galeri & detail NFT
- `Gambar3.3_Deploy_Sepolia_Etherscan.png` — Bukti deploy kontrak di Etherscan Sepolia

---

## Arsitektur Sistem (3 Lapis)

| Lapis | Teknologi | Port | Peran |
|-------|-----------|------|-------|
| Frontend | React + Vite, Web3, MetaMask | 5173 | Antarmuka kreator/kurator/pengunjung, galeri, detail NFT, verifikasi |
| Backend | FastAPI + SQLite + Alembic, Pinata IPFS | 8000 | API REST, autentikasi JWT, logika kurasi, manajemen karya |
| AI Service | FastAPI, CNN MobileNetV2 + SVM, Gemini Vision | 8100 | Klasifikasi citra kuliner, fallback otomatis, atribut sensorik |
| Blockchain | Solidity, ERC-721 + AccessControl (OpenZeppelin), Hardhat | 8545 (lokal) / Sepolia | Smart contract `KatalogKuliner.sol`, mint NFT, catatan on-chain |

**Smart contract (Sepolia):** `0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138`  
**Alamat kurator:** `0x015f8B68771F7D3Fd819749beD6dB49c82d47d57`  
**Uji unit Hardhat:** 28 kasus lulus, statement coverage 88,89%

---

## Fitur Utama

- Landing, galeri publik (cari, filter, paginasi), detail karya dengan rantai bukti, verifikasi blockchain
- Login/logout dengan peran kreator / kurator / pengunjung, tanda tangan dompet EIP-191
- Dashboard kreator: form, unggah foto, klasifikasi AI, koreksi kategori, draf, riwayat
- Dashboard kurator: antrean, tinjau, setujui/revisi/tolak, penerbitan token (mint NFT)
- Klasifikasi AI: kategori makanan, confidence score, atribut sensorik, mekanisme fallback

---

## Persyaratan Sistem

- Python ≥ 3.11 (diuji 3.13), Node ≥ 20 (diuji 22), npm
- Untuk klasifikasi foto: siapkan `GEMINI_API_KEY` (key `AQ.` untuk Vertex AI Express Mode atau `AIza...` untuk Gemini API)
- Opsional: MetaMask, node IPFS Kubo, PostgreSQL, API key LLM
- PyTorch CPU hanya diperlukan untuk eksperimen pipeline CNN/SVM lama

---

## Instalasi

```bash
# 1. Salin templat environment dan isi variabel yang diperlukan (JANGAN commit .env asli)
cp .env.example .env
# lalu isi JWT_SECRET, GEMINI_API_KEY, dan variabel lain sesuai kebutuhan

# 2. Buat dan aktifkan virtual environment Python
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

# 3. Instal dependensi Python (backend + AI service)
pip install -r backend/requirements.txt -r AI/requirements.txt

# 4. Instal dependensi Node (frontend + blockchain)
(cd blockchain && npm install)
(cd frontend && npm install)
```

---

## Menjalankan Aplikasi (Lokal)

Jalankan 4 terminal terpisah:

**Terminal A — Blockchain Node (Hardhat, port 8545):**
```bash
cd blockchain
npx hardhat node
```

**Terminal B — Deploy Smart Contract ke node lokal:**
```bash
cd blockchain
npx hardhat run scripts/deploy.js --network localhost
# Salin alamat kontrak yang dihasilkan ke .env: CONTRACT_ADDRESS
```

**Terminal C — Backend API (FastAPI, port 8000):**
```bash
cd backend
alembic upgrade head
python -m app.cli create-curator --email kurator@contoh.id --name "Kurator" --password '...'
python -m app.cli seed-demo        # opsional: entri demo
uvicorn app.main:app --port 8000
```

**Terminal D — AI Service (FastAPI, port 8100):**
```bash
cd AI
uvicorn service.app:app --app-dir AI --port 8100
```

**Terminal E — Frontend (React + Vite, port 5173):**
```bash
cd frontend
npm run dev          # http://localhost:5173 (proksi /api -> :8000)
```

Buka browser ke `http://localhost:5173`.

Pada MetaMask, tambahkan jaringan lokal `http://127.0.0.1:8545` (chainId 31337) untuk uji lokal, atau jaringan **Sepolia Testnet** (`chainId: 11155111`) untuk uji publik. Kurator menghubungkan akun yang memegang `CURATOR_ROLE`; kreator menghubungkan akun lain.

---

## Pengujian

```bash
(cd blockchain && npx hardhat test && npx hardhat coverage)
(cd backend && python -m pytest tests)
python -m pytest AI/tests
(cd frontend && npm run build)
```

---

## Deployment Sepolia

Smart contract telah di-deploy ke **Ethereum Sepolia Testnet** (`chainId: 11155111`) pada alamat `0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138`. Langkah, variabel `.env`, dan pengaman lengkap ada di `BLOCKCHAIN_DOCUMENTATION.md`. Tidak ada private key di backend/frontend; transaksi aplikasi ditandatangani via MetaMask di browser.

---

## Keamanan Singkat

- Otorisasi ditegakkan di backend (JWT, peran dibaca dari DB) dan di kontrak (`AccessControl`)
- `.env` termasuk dalam `.gitignore`; EXIF foto dibuang; token JWT disimpan di localStorage (masa berlaku 8 jam)
- CORS dibatasi; tidak ada data sensitif yang dikirim ke chain/IPFS
- File sensitif (`.env`, `katalog.db`, private key, API key) **DILARANG** diunggah ke repositori
