# LAPORAN EVALUASI & UPDATE PROGRES PROYEK
**Katalog Pengetahuan Kuliner Lokal Terpadu**  
**Kelompok 7 — Tema P7 (AI + Blockchain)**  
*Program Studi D4 Teknik Informatika Multimedia, Politeknik Negeri Samarinda*  
*Tanggal Evaluasi: 22 November 2026*

> **Catatan status:** dokumen ini adalah snapshot 22 November. Audit kode terbaru pada 24 November dicatat di `PROJECT_STATUS.md` dan `TESTING_REPORT.md`. Koreksi penting untuk snapshot ini: 3 kategori kuliner kini sudah final (`provisional: false`); konfigurasi Sepolia belum lengkap; MetaMask asli belum diuji.

---

## 1. Ringkasan Eksekutif

Laporan ini disusun secara **objektif, kritis, dan berbasis audit faktual repositori**. Evaluasi ini memisahkan secara tegas antara **kematangan kode program (software engineering/scaffolding)** dengan **substansi riset terapan (data kuliner, model AI, on-chain testnet, dan validasi pengguna)**.

* **Estimasi Progres Riil Menuju Final:** **52% – 55%**
* **Status Platform Web Lokal:** **Berjalan (100% End-to-End di Mesin Lokal)**
* **Status Komponen AI:** **Kerangka Kode Siap, 0% Data & Model Nyata**
* **Status Komponen Blockchain:** **Teruji di Hardhat Lokal, 0% Testnet Publik (Sepolia)**
* **Status Pengujian Usability:** **Template Tersedia, 0 Responden Riil**

> [!CAUTION]
> **Peringatan Penting Kelompok:**  
> Tampilan antarmuka website dan demo yang berjalan mulus saat ini **bukan indikator bahwa proyek sudah 80%–90% selesai**. Penguji akademik dan dosen pembimbing akan menuntut **angka metrik performa AI riil (Akurasi/F1/Confusion Matrix)** dan **bukti hash transaksi on-chain testnet publik**. Selama kedua hal ini belum ada, proyek belum memenuhi kriteria kelulusan tema P7.

---

## 2. Matriks Pembobotan & Capaian Progres

Penilaian progres dihitung dengan bobot akademik terstandarisasi untuk proyek bertema *AI + Blockchain*:

| No | Pilar Evaluasi | Bobot | Capaian Kode | Capaian Substansi Nyata | Skor Efektif | Kontribusi |
|:--:|---|:---:|:---:|:---:|:---:|:---:|
| 1 | **Rekayasa Web (Frontend + Backend API)** | 30% | 90% | 80% | 85% | **25.5%** |
| 2 | **Smart Contract & Blockchain** | 25% | 85% | 40% | 60% | **15.0%** |
| 3 | **Sistem AI (CNN + SVM + LLM)** | 25% | 75% | 10% | 30% | **7.5%** |
| 4 | **Penyimpanan Terdesentralisasi (IPFS)** | 10% | 70% | 30% | 40% | **4.0%** |
| 5 | **Pengujian Usability & Validasi Lapangan** | 10% | 40% | 0% | 25% | **2.5%** |
| **TOTAL** | **Semua Komponen** | **100%** | — | — | — | **54.5%** |

---

## 3. Audit Faktual Kondisi Komponen (Realita vs Ilusi)

### 3.1. Frontend & Backend Web Platform
* **Yang Sudah Selesai:**
  * Frontend React 18 + Vite berhasil di-*build* tanpa galat (`dist/` siap produksi).
  * Backend FastAPI menyediakan 38 *endpoint* REST API mencakup autentikasi (JWT), manajemen peran (Kreator, Kurator, Publik), unggah gambar, integrasi IPFS, dan verifikasi hash transaksi.
  * Migrasi database SQLite (`backend/katalog.db`) via Alembic berhasil dijalankan.
  * Tersedia 6 entri kuliner berlabel `DEMO` beserta akun uji coba (`kreator.demo@example.test` dan `kurator.demo@example.test`).
* **Yang Belum Selesai:**
  * Pengujian migrasi pada basis data produksi target (PostgreSQL) belum pernah dieksekusi.
  * Penyimpanan JWT masih di `localStorage` (catatan mitigasi risiko XSS tercatat di dokumentasi, alternatif `httpOnly cookie` belum diimplementasikan).
  * Audit aksesibilitas otomatis (*Lighthouse/axe*) belum dilakukan.

### 3.2. Kecerdasan Buatan (AI)
* **Yang Sudah Selesai:**
  * Skrip pipeline lengkap: `audit_dataset.py`, `make_splits.py`, `train_cnn.py`, `train_svm.py`, `evaluate.py`, dan `run_experiment.py`.
  * Layanan mikro AI berbasis FastAPI di port 8100 (mengembalikan HTTP 503 jika model belum dimuat, sesuai rancangan pengaman).
  * Kerangka 10 skenario evaluasi LLM untuk penyusunan draf cerita bersumber.
* **Fakta Keras & Kesenjangan:**
  * **Folder `AI/dataset/raw/` kosong.** Belum ada 1 pun foto kuliner asli yang dikumpulkan.
  * **Model CNN dan SVM belum pernah dilatih.** File bobot model belum ada di `AI/models/checkpoints/`.
  * **Seluruh 20 pengujian unit AI saat ini hanya menggunakan data sintetis geometri (SMOKE test)** berupa pola lingkaran/garis acak.
  * **Tidak ada metrik akurasi, presisi, recall, F1-score, maupun confusion matrix riil.**
  * Fitur LLM masih mati (`LLM_PROVIDER=none`) karena belum ada API key dan model yang dikonfigurasi.
  * Tiga kategori resmi sudah disetujui (Nasi Kuning Samarinda, Ayam Cincane, Amplang Samarinda); dataset foto nyata belum tersedia.

### 3.3. Smart Contract & Blockchain
* **Yang Sudah Selesai:**
  * Smart Contract ERC-721 `KatalogKuliner.sol` menerapkan `AccessControl`, ID karya unik, dan URI metadata yang tidak dapat diubah setelah mint. Pengujian tambahan untuk preflight/record-tx berada di `blockchain/test/EvidenceTools.test.js`; tidak ada kontrak `EvidenceTools.sol`.
  * 28 tes unit Hardhat lokal lulus 100% dengan *coverage* 100% *statements, branches, functions, and lines*.
  * Skrip perlindungan jaringan (`deploy.js` menolak deploy publik tanpa flag konfirmasi eksplisit).
* **Fakta Keras & Kesenjangan:**
  * **Kontrak belum pernah di-deploy ke jaringan publik (Ethereum Sepolia).**
  * Tidak ada transaksi on-chain nyata; semua pengujian masih di lingkungan memori lokal Hardhat (`chainId 31337`).
  * `SEPOLIA_RPC_URL` dan `DEPLOYER_PRIVATE_KEY` belum tersedia; konfigurasi aplikasi saat ini masih untuk Hardhat lokal. Preflight offline terbaru: 2 FAIL, 4 WARN, 4 OK.
  * Pengujian frontend selama ini menggunakan *wallet shim mock*, belum pernah diuji secara langsung oleh manusia menggunakan ekstensi browser MetaMask asli.

### 3.4. Penyimpanan Terdesentralisasi (IPFS)
* **Yang Sudah Selesai:**
  * Arsitektur backend mendukung multi-provider (`local`, `kubo`, `pinata`).
  * Pengujian unit provider tiruan (*mock*) telah dibuat.
* **Fakta Keras & Kesenjangan:**
  * Mode aktif saat ini adalah `local` (hanya menyimpan berkas di folder disk `backend/storage`).
  * Metadata dan citra **tidak terdistribusi ke jaringan IPFS publik**. Pihak luar tidak dapat memverifikasi CID konten.

### 3.5. Pengujian Usability & Validasi Lapangan
* **Yang Sudah Selesai:**
  * Template instrumen pengujian pengguna telah tersedia di `docs/USABILITY_TEST_TEMPLATE.md`.
* **Fakta Keras & Kesenjangan:**
  * **Pengujian belum pernah dilaksanakan.** Belum ada data waktu pengerjaan tugas (*task completion time*), tingkat keberhasilan (*success rate*), maupun skor *System Usability Scale* (SUS) dari pengguna riil.

---

## 4. Rincian Langkah Kerja Menuju 100% Final

Berikut adalah urutan instruksi kerja teknis yang harus diselesaikan kelompok:

```
[Tahap 1: Keputusan Kategori] ──► [Tahap 2: Dataset & Training AI] ──► [Tahap 3: Uji Skenario LLM]
                                                                                │
                                                                                ▼
[Tahap 6: Usability & Laporan] ◄── [Tahap 5: Deploy Sepolia] ◄── [Tahap 4: Pinning IPFS]
```

### Tahap 1: Penetapan Kategori Final (Selesai)
Tiga kelas sudah ditetapkan pada `config/categories.json` dengan `provisional: false`: Nasi Kuning Samarinda, Ayam Cincane, dan Amplang Samarinda. Tidak perlu mengulang keputusan ini; langkah berikutnya adalah mengumpulkan dataset foto nyata berizin.

### Tahap 2: Pengumpulan Dataset & Pelatihan Model AI Riil
1. Kumpulkan minimal 30 foto berkualitas per kelas (total ≥90 foto) yang memiliki izin/dokumentasi mandiri.
2. Tempatkan foto di `AI/dataset/raw/` dan isi berkas `AI/dataset/manifest.csv` sesuai spesifikasi `MANIFEST_SPEC.md` (wajib menyertakan `group_id`).
3. Jalankan audit integritas dataset:
   ```powershell
   .\.venv\Scripts\python.exe AI/scripts/audit_dataset.py --manifest AI/dataset/manifest.csv --data-dir AI/dataset/raw
   ```
4. Lakukan pembagian data latih, validasi, dan uji:
   ```powershell
   .\.venv\Scripts\python.exe AI/scripts/make_splits.py --manifest AI/dataset/manifest.csv --output-dir AI/dataset/splits
   ```
5. Latih model pembanding (SVM) dan model utama (CNN):
   ```powershell
   .\.venv\Scripts\python.exe AI/scripts/train_svm.py --splits-dir AI/dataset/splits --output-dir AI/models/svm
   .\.venv\Scripts\python.exe AI/scripts/train_cnn.py --splits-dir AI/dataset/splits --output-dir AI/models/cnn
   ```
6. Jalankan evaluasi akhir pada *test set* dan simpan hasilnya:
   ```powershell
   .\.venv\Scripts\python.exe AI/scripts/evaluate.py --model-dir AI/models/cnn --test-data AI/dataset/splits/test.csv
   ```
7. Pindahkan angka Akurasi, F1-Score, dan grafik *Confusion Matrix* ke dalam `AI_DOCUMENTATION.md` dan laporan akhir.

### Tahap 3: Konfigurasi & Uji Skenario LLM
1. Tentukan penyedia layanan LLM (OpenAI / Anthropic / Gemini API via antarmuka kompatibel OpenAI).
2. Daftarkan API Key dan perbarui variabel di `.env`:
   ```env
   LLM_PROVIDER=openai_compatible (atau anthropic)
   LLM_API_KEY=your-api-key-here
   LLM_MODEL=your-model-name
   ```
3. Jalankan 10 skenario pengujian draf cerita kuliner:
   ```powershell
   .\.venv\Scripts\python.exe AI/scripts/run_llm_scenarios.py
   ```
4. Verifikasi bahwa *guardrail* backend bekerja menolak topik yang dilarang/tidak bersumber.

### Tahap 4: Integrasi IPFS Publik
1. Buat akun gratis di penyedia pinning IPFS (disarankan **Pinata** untuk kemudahan testnet).
2. Dapatkan API JWT Pinata, lalu perbarui berkas `.env`:
   ```env
   IPFS_PROVIDER=pinata
   IPFS_PINATA_JWT=your_pinata_jwt_token
   ```
3. Uji alur penerbitan hidangan hingga gambar dan metadata metadata JSON dapat diakses melalui gateway IPFS publik (`https://ipfs.io/ipfs/<CID>`).

### Tahap 5: Deployment Blockchain ke Ethereum Testnet Sepolia
1. Siapkan 1 dompet MetaMask baru khusus akun latihan deployer (tanpa saldo mainnet).
2. Dapatkan saldo faucet minimal 0.1 Sepolia ETH dari faucet resmi (Google Cloud Web3 Faucet atau PoW Sepolia Faucet).
3. Dapatkan RPC HTTPS URL dari penyedia node (Alchemy, Infura, atau QuickNode).
4. Konfigurasikan `.env`:
   ```env
   SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/YOUR_KEY
   DEPLOYER_PRIVATE_KEY=private_key_wallet_latihan
   CHAIN_ID=11155111
   CHAIN_NAME=Ethereum Sepolia
   EXPLORER_TX_URL=https://sepolia.etherscan.io/tx/
   EXPLORER_ADDRESS_URL=https://sepolia.etherscan.io/address/
   ```
5. Jalankan verifikasi preflight Sepolia:
   ```powershell
   node blockchain/scripts/preflight-sepolia.js
   ```
6. Eksekusi deployment resmi setelah disetujui kelompok:
   ```powershell
   $env:CONFIRM_REAL_NETWORK_DEPLOY="yes"
   cmd.exe /c "cd blockchain && npx.cmd hardhat run scripts/deploy.js --network sepolia"
   ```
7. Masukkan alamat kontrak yang dihasilkan ke `CONTRACT_ADDRESS` pada `.env`.
8. Lakukan transaksi minting perdana di Sepolia melalui antarmuka web dengan MetaMask asli, lalu simpan hash transaksi sebagai bukti on-chain.

### Tahap 6: Pelaksanaan Uji Usability & Penulisan Laporan Akhir
1. Rekrut minimal 3 partisipan uji (1 Kreator, 1 Kurator, 1 Pengunjung umum).
2. Ikuti skenario instruksi di `docs/USABILITY_TEST_TEMPLATE.md`.
3. Catat metrik efektivitas, efisiensi waktu, dan umpan balik pengguna.
4. Lampirkan hasil pengujian ke dalam `TESTING_REPORT.md` dan berkas naskah tugas akhir.

---

## 5. Ringkasan Kebutuhan Tindakan Segera

| Prioritas | Aksi | Pihak Bertanggung Jawab | Target Keluaran |
|:---:|---|---|---|
| **P1** | Kumpulkan dataset foto berizin dan isi manifest | Anggota Kelompok | Foto & `AI/dataset/manifest.csv` |
| **P2** | Siapkan RPC Sepolia dan wallet latihan; minta persetujuan eksplisit sebelum deploy | Anggota Divisi Blockchain | Preflight lulus tanpa mengaktifkan deploy sebelum disetujui |
| **P3** | Tentukan layanan pinning IPFS dan penyedia LLM | Anggota Divisi Backend/AI | Konfigurasi `.env` teruji tanpa membagikan secret |

---
*Laporan ini disimpan otomatis di repositori pada berkas: `LAPORAN_PROGRESS_PROJEK.md`.*
