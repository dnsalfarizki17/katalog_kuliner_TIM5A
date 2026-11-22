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
| T13 | Kategori dibaca dari `config/categories.json`, sebelumnya berstatus sementara, kini telah difinalisasi per T25. | Proposal: tiga kategori harus bersumber dari satu konfigurasi terpadu. |

## B. Keputusan terbuka (perlu keputusan kelompok — TIDAK dikarang)

1. ~~**Tiga kategori hidangan** dan nama kelasnya~~ → **SELESAI**: Disetujui pengguna proyek pada 22 November 2026: Class 0: Nasi Kuning Samarinda, Class 1: Ayam Cincane, Class 2: Amplang Samarinda (status `provisional: false`).
2. **Dataset**: sumber foto, izin penggunaan, jumlah, siapa kontributornya. Belum ada foto asli sama sekali di repositori.
3. **Arsitektur CNN** final (opsi tersedia: `small_cnn`, `resnet18`, `mobilenet_v3_small`) dan **bobot pralatih** — unduhan bobot ImageNet tidak dapat dilakukan dari workspace ini; harus disediakan lewat `--weights-path` atau dilatih di mesin dengan internet, dengan asal/versi/lisensi dicatat.
4. **Penyedia & model LLM** serta API key (proposal: perlu disahkan kelompok).
5. **Layanan pinning IPFS** (Pinata/Kubo/lain).
6. **Penyedia RPC Sepolia** dan akun latihan MetaMask untuk deployment — **belum ada deployment Sepolia**; tidak dilakukan tanpa persetujuan eksplisit.
7. Kebijakan lisensi default yang diperbolehkan galeri.
8. Calon 3 pengguna sukarela untuk uji usability.

## C. Keputusan tambahan (dibuat selama implementasi backend/AI/frontend/E2E)

| # | Keputusan | Alasan |
|---|-----------|--------|
| T14 | Status tambahan `rejected` dan jalur `abort`/`retry` pada publikasi (penolakan wallet → `approved`, revert → `failed` → `approved`). | Penolakan wallet bukan kegagalan transaksi; tidak boleh ada status "published" palsu. |
| T15 | Guardrail LLM berlapis: minimal 2 fakta, filter topik terlarang (gizi/kalori/alergi/halal/dll., regex deterministik), fakta dibungkus `<fakta_katalog>` sebagai data, penanda penolakan `TIDAK_DIDUKUNG_KATALOG:`, narasi berversi + wajib "Terima" oleh manusia. | Narasi hanya dari fakta katalog yang tervalidasi. **Filter kata kunci adalah heuristik**, bukan jaminan. |
| T16 | Provider IPFS `local` = CIDv1 raw sha2-256 di disk, hanya DEV; tidak dianggap pinning publik. | Tidak ada layanan pinning yang dipilih kelompok. |
| T17 | E2E memakai shim `window.ethereum` yang meneruskan ke akun terbuka Hardhat lokal; tidak ada private key di repositori. | MetaMask asli tidak dapat dipasang di workspace. Hasil E2E tidak diklaim sebagai uji MetaMask. |
| T18 | AI service di E2E dijalankan **tanpa** checkpoint; jalur "model tidak tersedia" yang diuji. | Tidak ada dataset/model nyata; tidak boleh memalsukan hasil klasifikasi. |
| T19 | Tes pipeline AI memakai data sintetis berlabel **SMOKE**; hasilnya hanya membuktikan kode berjalan. | Tidak ada dataset nyata. |
| T20 | Migrasi diuji hanya di SQLite (up/down/up). | PostgreSQL tidak tersedia. Tetap terbuka. |
| T21 | JWT HS256 (480 menit) di localStorage untuk MVP. | Sederhana; risiko XSS dicatat, alternatif cookie httpOnly dicatat sebagai pekerjaan lanjutan. |
| T22 | Hardhat: `HARDHAT_NO_THROW` hanya untuk tes backend agar transaksi revert tetap ditambang (status 0). | Menguji jalur `failed` dengan receipt nyata. |
| T23 | Tipografi frontend Bricolage Grotesque + Source Serif 4 (fontsource, tanpa CDN). | Identitas visual khusus kuliner; tanpa dependensi eksternal saat runtime. |
| T24 | Defensive exception handling pada `scripts/verify_local.ps1` untuk mendeteksi runtime WindowsApps stub/alias tanpa menghentikan seluruh script verifikasi. | Di Windows 10/11, alias Store yang tidak aktif/rusak melempar terminating error `NativeCommandFailed` saat dipanggil dengan `$ErrorActionPreference = "Stop"`. Try/catch memastikan script dapat terus menyelesaikan pemeriksaan keamanan dan mencatat log dengan lengkap. |
| T25 | Tiga kategori kuliner lokal resmi disetujui pengguna proyek pada 22 November 2026: Class 0: Nasi Kuning Samarinda (`nasi-kuning-samarinda`), Class 1: Ayam Cincane (`ayam-cincane`), Class 2: Amplang Samarinda (`amplang-samarinda`). Field `provisional` diatur ke `false`. | Rekomendasi di `docs/REKOMENDASI_KATEGORI_KULINER.md` disetujui pengguna proyek sebagai perwakilan untuk mengunci label mapping AI, skema database, dan UI. Catatan: Pengesahan formal oleh seluruh anggota kelompok tetap dicatat secara akademik saat evaluasi tim. |
