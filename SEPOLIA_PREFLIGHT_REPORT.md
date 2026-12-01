# Sepolia Preflight Report — Katalog Kuliner (P7 Kelompok 7)

> **Pembaruan audit 24 November 2026:** preflight offline dijalankan ulang setelah workspace memiliki dependency Hardhat. Hasil: **2 FAIL** (RPC Sepolia dan private key deployer belum diisi), **4 WARN** (admin fallback, backend masih di chain lokal, explorer URL, pemeriksaan online dilewati), **4 OK** (curator address terisi, persetujuan deploy belum diaktifkan, artefak/ABI/ukuran kontrak tersedia). Nilai `.env` tidak ditampilkan. Tidak ada RPC publik atau transaksi yang dijalankan.

> [!IMPORTANT]
> Dokumen ini bersifat **informatif**. Tidak ada deployment atau transaksi yang dijalankan saat membuat dokumen ini. Deployment hanya boleh dilakukan setelah semua prasyarat terpenuhi dan mendapat persetujuan eksplisit dari anggota kelompok.

---

## 1. Ringkasan Kesiapan (Checklist Offline)

| # | Pemeriksaan | Status | Keterangan |
|---|---|---|---|
| 1 | `SEPOLIA_RPC_URL` | ❌ FAIL | Belum diisi — menunggu kelompok pilih provider (Infura/Alchemy/QuickNode) |
| 2 | `DEPLOYER_PRIVATE_KEY` | ❌ FAIL | Belum ada — perlu akun latihan MetaMask baru (TANPA dana nyata) |
| 3 | `ADMIN_ADDRESS` | ⚠️ WARN | Kosong — akan menggunakan alamat deployer sebagai fallback |
| 4 | `CURATOR_ADDRESS` | ✅ OK | Terisi; pastikan alamat yang dipakai adalah wallet kurator untuk jaringan tujuan |
| 5 | `CONFIRM_REAL_NETWORK_DEPLOY` | ✅ OK | Belum `yes` — ini benar sebelum ada persetujuan eksplisit |
| 6 | `CHAIN_ID` backend | ⚠️ WARN | Masih `31337` (Hardhat lokal) — ubah ke `11155111` **setelah** deploy |
| 7 | `EXPLORER_TX_URL` | ⚠️ WARN | Kosong — isi `https://sepolia.etherscan.io/tx/` |
| 8 | Artefak kompilasi | ✅ OK | Artefak kompilasi tersedia; runtime bytecode 7.214 byte |
| 9 | ABI (`KatalogKuliner.json`) | ✅ OK | File `abi/KatalogKuliner.json` sudah ada di Git |
| 10 | Ukuran bytecode kontrak | ✅ OK | 7.214 byte — jauh di bawah batas EIP-170 (24.576 byte) |
| 11 | Pemeriksaan online (RPC) | ⚠️ WARN | Dilewati — mode offline (aktifkan dengan `PREFLIGHT_ONLINE=1`) |

**Hasil pemeriksaan terakhir (offline, 2026-11-24):** 4 ✅ OK · 4 ⚠️ WARN · 2 ❌ FAIL

Deployment **belum siap**. Dua FAIL kritis (`SEPOLIA_RPC_URL` dan `DEPLOYER_PRIVATE_KEY`) harus diselesaikan terlebih dahulu.

---

## 2. Langkah Deployment (Urutan Eksak)

Ikuti urutan ini secara berurutan. **Jangan lewati langkah.**

### Tahap 0 — Persiapan Lingkungan

```bash
# Install dependencies
cd blockchain
npm ci
```

### Tahap 1 — Isi File `.env`

Tambahkan variabel berikut ke file `.env` di root proyek (atau `blockchain/.env`):

```env
# Wajib untuk Sepolia
SEPOLIA_RPC_URL=https://<provider>.infura.io/v3/<api-key>   # atau Alchemy/QuickNode
DEPLOYER_PRIVATE_KEY=0x<64-hex-chars>                        # akun latihan BARU, TANPA dana nyata

# Disarankan diisi
ADMIN_ADDRESS=0x<alamat-admin>
CURATOR_ADDRESS=0x<alamat-kurator>
EXPLORER_TX_URL=https://sepolia.etherscan.io/tx/

# Jangan diubah dulu — isi SETELAH deploy berhasil
# CHAIN_ID=11155111

# Hanya isi setelah ada persetujuan kelompok
# CONFIRM_REAL_NETWORK_DEPLOY=yes
```

### Tahap 2 — Jalankan Preflight Offline

```bash
cd blockchain
npx hardhat run scripts/preflight-sepolia.js
```

Pastikan tidak ada ❌ FAIL pada output sebelum lanjut.

### Tahap 3 — Jalankan Preflight Online (Opsional, Disarankan)

```bash
cd blockchain
PREFLIGHT_ONLINE=1 npx hardhat run scripts/preflight-sepolia.js
```

Pemeriksaan tambahan yang dilakukan:
- Verifikasi `chainId` dari RPC cocok dengan Sepolia (11155111)
- Cek saldo ETH testnet deployer (harus cukup untuk gas)
- Estimasi gas deploy kontrak

### Tahap 4 — Kompilasi Kontrak

```bash
cd blockchain
npx hardhat compile
```

### Tahap 5 — Persetujuan Kelompok

Semua anggota kelompok menyatakan persetujuan secara eksplisit (misalnya melalui chat grup atau meeting). Setelah ada persetujuan:

```env
# Tambahkan ke .env
CONFIRM_REAL_NETWORK_DEPLOY=yes
```

### Tahap 6 — Deploy ke Sepolia

```bash
cd blockchain
npx hardhat run scripts/deploy.js --network sepolia
```

Script akan:
- Menolak deploy jika `CONFIRM_REAL_NETWORK_DEPLOY` bukan `yes`
- Menulis hasil ke `deployments/sepolia-11155111.json` (address, chainId, txHash, block, gasUsed, ABI, status, note)
- Mencetak variabel `.env` yang perlu diperbarui
- Menampilkan tautan Etherscan

### Tahap 7 — Perbarui Konfigurasi Backend

Setelah deploy berhasil, perbarui `.env` backend:

```env
CHAIN_ID=11155111
CONTRACT_ADDRESS=<address dari deployments/sepolia-11155111.json>
```

---

## 3. Yang Harus Diverifikasi Setelah Deploy

| # | Verifikasi | Cara |
|---|---|---|
| 1 | Transaksi dikonfirmasi | Buka tautan Etherscan yang dicetak script, pastikan Status: Success |
| 2 | `deployments/sepolia-11155111.json` terbentuk | Cek file ada dan berisi `address`, `txHash`, `block`, `gasUsed` |
| 3 | `CHAIN_ID` backend diperbarui ke `11155111` | Periksa `.env` backend |
| 4 | Backend bisa baca receipt dari Sepolia RPC | Jalankan skenario mint via backend, pantau log `chain.py` |
| 5 | Event `WorkMinted` terdeteksi | Backend `chain.py` memverifikasi `workId`, `creator`, `tokenURI` cocok |
| 6 | MetaMask (Sepolia) bisa connect ke dApp | Uji koneksi dompet di UI |
| 7 | Mint dari UI berhasil (testnet) | Jalankan satu mint nyata sebagai smoke test |

---

## 4. Peringatan Keamanan

> [!CAUTION]
> **JANGAN pernah menggunakan akun MetaMask yang berisi dana nyata (ETH mainnet) sebagai `DEPLOYER_PRIVATE_KEY`.** Gunakan akun baru yang dibuat khusus untuk latihan ini.

> [!CAUTION]
> **JANGAN commit file `.env` ke Git.** Pastikan `.env` ada di `.gitignore`. Periksa dengan `git status` sebelum `git add`.

> [!WARNING]
> `DEPLOYER_PRIVATE_KEY` tidak pernah ditampilkan di output preflight (diverifikasi dari `lib/preflight.js`). Namun tetap jaga agar tidak bocor ke log CI atau chat.

> [!WARNING]
> Sepolia ETH hanya untuk testnet. Dapatkan dari faucet resmi:
> - https://sepoliafaucet.com
> - https://faucet.quicknode.com/ethereum/sepolia
> Jangan beli ETH testnet dari pihak ketiga.

> [!NOTE]
> `CURATOR_ADDRESS` yang sama dengan `DEPLOYER_PRIVATE_KEY` berisiko: satu kunci bocor = semua peran terekspos. Gunakan alamat berbeda untuk produksi.

---

## 5. Yang TIDAK Dilakukan

Dokumen ini **hanya** mendokumentasikan status dan prosedur. Tidak ada tindakan berikut yang dilakukan:

- ❌ Tidak ada koneksi ke RPC Sepolia
- ❌ Tidak ada transaksi yang dikirim
- ❌ Tidak ada kontrak yang di-deploy
- ❌ Tidak ada `CONFIRM_REAL_NETWORK_DEPLOY=yes` yang ditetapkan
- ❌ Tidak ada private key yang diakses atau digunakan
- ❌ Tidak ada perubahan pada konfigurasi jaringan atau backend

Deployment hanya akan dilakukan setelah:
1. Semua ❌ FAIL pada checklist teratasi
2. Preflight online lulus
3. Semua anggota kelompok menyatakan persetujuan eksplisit
4. `CONFIRM_REAL_NETWORK_DEPLOY=yes` diisi secara sadar

---

*Dibuat otomatis oleh swarm doc-sepolia-group · P7 Kelompok 7 · Katalog Kuliner*
