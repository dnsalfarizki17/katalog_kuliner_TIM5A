# Panduan Menjalankan Fitur AI & Blockchain (Kelompok 7)

Dokumen ini menjelaskan cara menjalankan dan menguji seluruh metode **AI** dan **Blockchain** pada proyek **Katalog Pengetahuan Kuliner Lokal Terpadu**.

---

## 1. Menjalankan Semua Server Sekaligus (1-Klik)

Cukup **klik 2x** file:
`d:\katalog-kuliner\start_local.bat`

Skrip ini akan otomatis membuka 4 jendela:
1. **Blockchain Node (Hardhat)** pada `http://127.0.0.1:8545` (Chain ID 31337)
2. **AI Service (FastAPI)** pada `http://127.0.0.1:8100` (CNN + SVM)
3. **Backend API (FastAPI)** pada `http://localhost:8000` (Database & Logika Bisnis)
4. **Frontend (Vite + React)** pada `http://localhost:5173`

Browser Anda akan terbuka secara otomatis ke `http://localhost:5173`.

---

## 2. Cara Menguji Metode AI (Klasifikasi Visual)

### Status AI Saat Ini:
* Pustaka `PyTorch`, `Torchvision`, `Scikit-Learn`, `Scikit-Image`, dan `OpenCV` sudah terpasang.
* Model **CNN** (`AI/models/cnn.pt`) dan **SVM** (`AI/models/svm.joblib`) sudah dilatih untuk 3 kelas resmi:
  1. `nasi-kuning-samarinda`
  2. `ayam-cincane`
  3. `amplang-samarinda`
* Health Check AI: `http://127.0.0.1:8100/health` (Status: `ok`).

### Cara Menguji di Web:
1. Buka [http://localhost:5173](http://localhost:5173).
2. Login sebagai kreator:
   * **Email:** `kreator.demo@example.test`
   * **Password:** `demo-password-123`
3. Masuk ke menu **Dashboard Kreator** -> Buat Ajuan Baru / Edit Entri Draf.
4. Unggah foto hidangan kuliner (format JPG/PNG).
5. Klik tombol **"Klasifikasikan dengan AI"**.
6. Sistem akan memproses gambar:
   * **Model Utama CNN:** Mengembalikan saran kategori visual dan confidence score.
   * **Model Pembanding SVM (HSV + GLCM):** Mengembalikan prediksi alternatif untuk dibandingkan.
7. Kreator dapat menerima saran AI atau mengoreksi kategori secara manual sebelum mengajukan ke kurator.

---

## 3. Cara Menguji Metode Blockchain (ERC-721 + MetaMask)

### Konfigurasi Jaringan MetaMask:
Tambahkan jaringan kustom di ekstensi browser MetaMask:
* **Network Name:** `Hardhat Local`
* **RPC URL:** `http://127.0.0.1:8545`
* **Chain ID:** `31337`
* **Currency Symbol:** `ETH`

### Akun Siap Pakai (Import Private Key ke MetaMask):
1. **Akun Kurator (Memegang CURATOR_ROLE & Deployer):**
1. **Akun Kurator Pilihan Anda (Memegang CURATOR_ROLE):**
   * **Address:** `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`
   * **Private Key:** `0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a`
   * *Gunakan akun ini di MetaMask saat melakukan persetujuan dan minting token.*

2. **Akun Kurator Utama / Deployer Alternatif:**
   * **Address:** `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`
   * **Private Key:** `0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80`
   * *Gunakan akun ini di MetaMask saat melakukan persetujuan dan minting token.*

2. **Akun Kreator (Penerima Token Hak Cipta Digital):**
3. **Akun Kreator (Penerima Token Hak Cipta Digital):**
   * **Address:** `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`
   * **Private Key:** `0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d`

### Cara Menguji Transaksi On-Chain:
1. Login sebagai kurator di web:
   * **Email:** `kurator.demo@example.test`
   * **Password:** `demo-password-123`
2. Hubungkan dompet MetaMask Anda melalui tombol **"Hubungkan Wallet"** di navigasi atas (pastikan Akun Kurator aktif).
3. Buka menu **Antrean Kurasi** -> pilih karya yang siap diterbitkan.
4. Tinjau informasi, fakta, dan kategori kuliner.
5. Klik tombol **"Setujui & Terbitkan ke Blockchain"**.
6. Jendela MetaMask akan muncul untuk meminta konfirmasi tanda tangan transaksi mint ERC-721.
7. Klik **Confirm**.
8. Setelah transaksi berhasil, buka halaman **Detail** atau **Verifikasi Publik**:
   * Token ID on-chain, Transaction Hash, Alamat Kontrak, dan CID metadata IPFS akan tercatat secara permanen dan dapat diverifikasi.
