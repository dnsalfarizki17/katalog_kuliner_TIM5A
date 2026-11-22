# GROUP_REQUIREMENTS — Kebutuhan Keputusan dan Data Kelompok 7

_Dokumen ini mencatat seluruh prasyarat, data, akun, dan keputusan yang berada di luar kontrol teknis repositori dan harus disediakan oleh anggota Kelompok 7._
_Terakhir diperbarui: 2026-11-20 (Google Antigravity)._

---

## 1. Tabel Kebutuhan Kelompok

| No | Kebutuhan | Status | Penanggung Jawab | Dampak jika Terlambat | Langkah Berikutnya |
|:--:|---|:---:|:---:|---|---|
| **1** | **3 Kategori Kuliner Final** | ✅ SELESAI (22 Nov 2026) | Pengguna Proyek | Disetujui resmi: Class 0: Nasi Kuning Samarinda, Class 1: Ayam Cincane, Class 2: Amplang Samarinda. `config/categories.json` telah diperbarui (`provisional: false`). | Siap menerima pengumpulan foto nyata dari kelompok ke folder `AI/dataset/raw/<slug>/`. |
| **2** | **Dataset Foto Kuliner Nyata + `manifest.csv`** | 🔵 Menunggu Kelompok | Tim Data / Kreator Konten | Belum ada satu pun foto asli di `AI/dataset/raw/`. Pipeline AI saat ini hanya teruji data sintetis geometri SMOKE. Tidak ada akurasi/F1 nyata tanpa ini. | Kumpulkan foto berizin (minimal ~30/kelas, ≥5 grup berbeda/kelas). Isi `AI/dataset/manifest.csv` sesuai `MANIFEST_SPEC.md` dengan `group_id` yang benar. |
| **3** | **Bobot Pralatih ImageNet (Opsional)** | 🔵 Menunggu Kelompok | Tim AI/ML | Sandbox offline/terbatas memblokir unduhan langsung dari `pytorch.org` / HuggingFace. Eksperimen frozen vs fine-tuned terkontrol membutuhkan checkpoint lokal. | Unduh bobot PyTorch standard (ResNet-18 / MobileNet-V3) di laptop berinternet, simpan ke `AI/models/pretrained/`, jalankan via `--weights-path`. |
| **4** | **API Key & Provider LLM** | 🔵 Menunggu Kelompok | Tim Backend / AI | Fitur draf narasi LLM berstatus `LLM_PROVIDER=none`. 10 skenario pengujian LLM (`AI/evaluation/llm_scenarios.json`) belum pernah dipanggil ke model sungguhan. | Tentukan provider (`anthropic` atau `openai_compatible`), sediakan API key latihan, isi di `.env` lokal, jalankan `python AI/scripts/run_llm_scenarios.py`. |
| **5** | **Pilihan Layanan IPFS Publik (Kubo / Pinata)** | 🔵 Menunggu Kelompok | Tim Infrastruktur / DevOps | Provider saat ini adalah `local` (hanya DEV di disk lokal, tidak terpin publik). Halaman verifikasi menampilkan peringatan bahwa CID tidak publik. | Tentukan pakai Pinata (butuh `IPFS_PINATA_JWT`) atau node Kubo mandiri (`IPFS_KUBO_API_URL`), masukkan ke `.env`. |
| **6** | **Penyedia RPC Testnet Sepolia** | 🔵 Menunggu Kelompok | Tim Blockchain | `SEPOLIA_RPC_URL` di `.env` masih kosong. Preflight Sepolia gagal pada tahap RPC. | Buat endpoint RPC Sepolia gratis (via Alchemy, Infura, atau QuickNode), masukkan URL HTTPS ke `.env`. |
| **7** | **Wallet Latihan Deployer + Testnet ETH** | 🔵 Menunggu Kelompok | Deployer Blockchain | `DEPLOYER_PRIVATE_KEY` masih kosong. Deployment butuh saldo ETH Sepolia untuk gas contract creation. **Dilarang memakai akun pribadi/dana nyata!** | Buat wallet MetaMask latihan baru (0 balance mainnet), klaim ETH Sepolia dari faucet resmi (Google Cloud Web3 Faucet / Sepolia PoW), isi private key ke `.env`. |
| **8** | **Persetujuan Eksplisit Deployment Sepolia** | 🔵 Menunggu Kelompok | Seluruh Anggota Kelompok | Skrip `deploy.js` secara sadar memblokir eksekusi ke jaringan non-lokal jika `CONFIRM_REAL_NETWORK_DEPLOY != yes`. | Diskusi kelompok, pastikan kontrak siap, lalu setuju secara tertulis sebelum menjalankan deploy testnet. |
| **9** | **3 Relawan Uji Usability** | 🔵 Menunggu Kelompok | Tim UX / QA | Pengujian usability (3 pengguna × 3 tugas) baru berupa template instrumen di `docs/USABILITY_TEST_TEMPLATE.md`. | Jadwalkan 3 orang target pengguna untuk menguji skenario Kreator, Kurator, dan Pengunjung Publik, lalu catat waktu & umpan baliknya. |

---

## 2. Diagram Ketergantungan Alur (Dampak Urutan Eksekusi)

Urutan ketergantungan yang mutlak dipatuhi agar tidak terjadi kerja ganda:

```
[1. Kategori Final] 
         │
         ▼
[2. Pengumpulan Foto & Manifest] ───► [Audit Dataset] ───► [Grouped Split]
                                                                  │
                                                                  ▼
[3. Bobot Pralatih (Opsional)] ────────► [Training CNN & SVM] ───► [Evaluasi Sekali pada Test Set]
                                                                  │
                                                                  ▼
[4. API Key LLM] ──────────────────────► [Run 10 Skenario LLM] ──► [Laporan Metrik AI Nyata]
```

```
[6. RPC Sepolia] + [7. Wallet Latihan] 
         │
         ▼
[Preflight Sepolia Online] ───► [8. Persetujuan Tertulis] ───► [Deploy Kontrak Sepolia]
                                                                        │
                                                                        ▼
                               [Catat Contract Address & ABI] ───► [Konfigurasi .env Backend]
                                                                        │
                                                                        ▼
                               [9. 3 Relawan Usability] ──────► [Uji Integrasi End-to-End Publik]
```

---

## 3. Rekomendasi Tindakan Segera untuk Kelompok

1. **Prioritas #1 (Diskusi Kelompok):** Sepakati 3 nama kuliner lokal (misal: *Nasi Kuning Samarinda*, *Ayam Cincane*, *Rojak Singkawang* atau pilihan kelompok lainnya) agar slug di `config/categories.json` dapat difinalisasi.
2. **Prioritas #2 (Pengumpulan Berkas):** Setiap anggota menyumbangkan 10–15 foto dokumentasi pribadi kuliner terkait, mencatat asal usul dan latarnya ke dalam `manifest.csv`.
3. **Prioritas #3 (Akun Latihan Sepolia):** Salah satu anggota membuat akun MetaMask dummy khusus proyek dan mengambil faucet Sepolia 0.2 ETH.
