# PROJECT_DECISIONS — Katalog Pengetahuan Kuliner Lokal Terpadu (Kelompok 7, P7)

Sumber spesifikasi: `Proposal_Kelompok_7_Katalog_Pengetahuan_Kuliner_Revisi_Format.docx`.

## A. Keputusan teknis yang sudah diambil (beserta alasan)

| # | Keputusan | Alasan |
|---|-----------|--------|
| T1 | Satu repositori: `AI/`, `backend/`, `blockchain/`, `frontend/`, `config/`, `docs/`. | Proposal: satu aplikasi, satu repositori. |
| T2 | Workspace awal **kosong** (tidak ada aset praktikum), jadi memakai rekomendasi awal: React+Vite, FastAPI, PyTorch, scikit-learn, Hardhat, ethers.js, Sepolia. | Tidak ada teknologi yang harus dipertahankan. |
| T3 | **Database: SQLAlchemy 2 + Alembic, portabel.** SQLite untuk pengembangan/pengujian lokal, PostgreSQL via `DATABASE_URL`. | Server PostgreSQL tidak dapat dipasang di workspace ini (tidak ada paket apt, tidak ada Docker daemon). Kode tidak memakai fitur khusus SQLite. **Migrasi belum diuji pada PostgreSQL sungguhan** — tercatat sebagai masalah terbuka. |
| T4 | AI Service = aplikasi FastAPI terpisah (`AI/service`) yang dipanggil backend lewat HTTP. | Memenuhi "menyediakan API agar dapat dipanggil backend" dan skenario "layanan/model AI gagal". |
| T5 | Kompilasi Solidity memakai **solc-js dari paket npm** (`solc@0.8.28`) lewat override subtask di `hardhat.config.js`. | `binaries.soliditylang.org` tidak dapat diakses dari workspace. Set `USE_NATIVE_SOLC=1` untuk perilaku standar Hardhat. |
| T6 | Kontrak: OpenZeppelin v5 `ERC721URIStorage` + `AccessControl`; tanpa fungsi pengubah URI; ID karya tidak dapat dipakai ulang. | Aturan keamanan proposal bagian 5. |
| T7 | Backend **hanya membaca** blockchain (web3 read-only). Tidak ada private key di backend. Status `published` hanya setelah backend memverifikasi receipt + event `WorkMinted` dari RPC. | Proposal: backend AI tidak menandatangani transaksi; status tidak boleh palsu. |
| T8 | Status karya: draft, submitted, reviewing, revision, approved, publishing, published, failed **+ rejected** (penolakan final oleh kurator). | Dashboard kurator memerlukan "Penolakan" dan "Catatan revisi" yang berbeda. |
| T9 | Alamat wallet kreator/kurator dibuktikan lewat tanda tangan pesan (EIP-191), bukan sekadar diketik. | Token hanya boleh dikirim ke alamat yang terbukti dikuasai kreator. |
| T10 | Gambar upload di-decode ulang dan disimpan **tanpa EXIF/GPS**. | Gambar dapat berakhir di IPFS publik; data lokasi bersifat sensitif. |
| T11 | Penyedia IPFS dapat dikonfigurasi: `local` (DEV), `kubo`, `pinata`. | Proposal belum menetapkan layanan pinning. `local` **bukan** pinning publik dan diberi label DEV. |
| T12 | Penyedia LLM dapat dikonfigurasi: `none`, `anthropic`, `openai_compatible`. Tanpa API key → pesan konfigurasi jelas. | Proposal belum menetapkan penyedia. |
| T13 | Kategori dibaca dari `config/categories.json`, ditandai **sementara**. | Proposal: tiga kategori belum ditetapkan; tidak boleh mengarang. |

## B. Keputusan terbuka (perlu keputusan kelompok — TIDAK dikarang)

1. **Tiga kategori hidangan** dan nama kelasnya (`config/categories.json`).
2. **Dataset**: sumber foto, izin penggunaan, jumlah, siapa kontributornya. Belum ada foto asli sama sekali di repositori.
3. **Arsitektur CNN** final (opsi tersedia: `small_cnn`, `resnet18`, `mobilenet_v3_small`) dan **bobot pralatih** — unduhan bobot ImageNet tidak dapat dilakukan dari workspace ini; harus disediakan lewat `--weights-path` atau dilatih di mesin dengan internet, dengan asal/versi/lisensi dicatat.
4. **Penyedia & model LLM** serta API key (proposal: perlu disahkan kelompok).
5. **Layanan pinning IPFS** (Pinata/Kubo/lain).
6. **Penyedia RPC Sepolia** dan akun latihan MetaMask untuk deployment — **belum ada deployment Sepolia**; tidak dilakukan tanpa persetujuan eksplisit.
7. Kebijakan lisensi default yang diperbolehkan galeri.
8. Calon 3 pengguna sukarela untuk uji usability.
