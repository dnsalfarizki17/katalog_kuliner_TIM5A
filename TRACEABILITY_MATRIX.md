# Matriks Keterlacakan Persyaratan (Traceability Matrix)
## P7 Kelompok 7 — Katalog Pengetahuan Kuliner Lokal Terpadu

> [!NOTE]
> Dokumen ini dibuat berdasarkan handover Claude 2026-11-20 dan audit statis kode.
> Tes **TIDAK** direproduksi ulang di lingkungan Antigravity (Node.js/Python tidak tersedia di sandbox).
> Semua klaim "lulus" mengacu pada hasil yang dilaporkan dari lingkungan pengembang lokal.

**Terakhir diperbarui:** 2026-11-20  
**Commit HEAD:** 5ebc730 (branch master, 111 file terlacak Git)

---

## Legenda Status

| Simbol | Arti |
|--------|------|
| ✅ IMPLEMENTED & TESTED | Ada kode, ada tes yang lulus (lokal) |
| 🟡 IMPLEMENTED | Ada kode, belum diuji atau diuji parsial/mock |
| 🔵 WAITING GROUP | Menunggu keputusan/data kelompok |
| ❌ NOT IMPLEMENTED | Belum ada kode |
| ⚪ NOT VERIFIED | Ada kode tapi tes belum bisa direproduksi ulang |

---

## A. Persyaratan Aplikasi

| ID | Persyaratan Proposal | Komponen | Lokasi Source Code | Bukti Pengujian | Status | Kekurangan |
|----|---------------------|----------|--------------------|-----------------|--------|------------|
| APP-01 | Autentikasi pengguna (register, login, JWT) | Backend — auth router | `backend/app/routers/auth.py` | `backend/tests/test_api_flow.py` — skenario login/register lulus 56/56 (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | JWT disimpan di localStorage (risiko XSS dicatat, belum dimitigasi) |
| APP-02 | Peran Kreator: upload foto & metadata hidangan | Backend — dishes router | `backend/app/routers/dishes.py` | `backend/tests/test_api_flow.py` S1 alur kreator; S2 validasi berkas rusak | ✅ IMPLEMENTED & TESTED | — |
| APP-03 | Peran Kurator: review dan setujui/tolak kiriman | Backend — curation router | `backend/app/routers/curation.py` | `backend/tests/test_api_flow.py` S1 alur kurator; S5 abort→approved | ✅ IMPLEMENTED & TESTED | — |
| APP-04 | Peran Kurator: mint NFT setelah disetujui | Backend — publish router + chain service | `backend/app/routers/publish.py`, `backend/app/services/chain.py` | `backend/tests/test_chain_e2e.py` S1 mint kontrak nyata (8 tes integrasi Hardhat) | ✅ IMPLEMENTED & TESTED | Memerlukan node Hardhat lokal aktif untuk tes E2E |
| APP-05 | Halaman galeri publik | Frontend — Gallery page | `frontend/src/pages/Gallery.jsx` | E2E Playwright 49/49 (dilaporkan lokal, wallet shim ke akun Hardhat) | ✅ IMPLEMENTED & TESTED | Bukan MetaMask asli; E2E tidak direproduksi di Antigravity |
| APP-06 | Halaman detail hidangan | Frontend — DishDetail page | `frontend/src/pages/DishDetail.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-07 | Halaman verifikasi keaslian (CID + on-chain) | Frontend — Verify page | `frontend/src/pages/Verify.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-08 | Dashboard kreator | Frontend — CreatorDashboard page | `frontend/src/pages/CreatorDashboard.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-09 | Dashboard kurator | Frontend — CuratorDashboard page | `frontend/src/pages/CuratorDashboard.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-10 | Halaman review kurator (per kiriman) | Frontend — CuratorReview page | `frontend/src/pages/CuratorReview.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-11 | Editor hidangan (tambah/edit metadata) | Frontend — DishEditor page | `frontend/src/pages/DishEditor.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-12 | Halaman landing | Frontend — Landing page | `frontend/src/pages/Landing.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-13 | Halaman autentikasi (UI login/register) | Frontend — Auth page | `frontend/src/pages/Auth.jsx` | E2E Playwright 49/49 | ✅ IMPLEMENTED & TESTED | Idem APP-05 |
| APP-14 | Koneksi wallet (ethers v6) | Frontend — ethers integration | `frontend/src/` (ethers v6) | E2E dengan wallet shim ke akun Hardhat terbuka | 🟡 IMPLEMENTED | MetaMask asli belum diuji; hanya shim akun terbuka |
| APP-15 | Endpoint publik (baca tanpa autentikasi) | Backend — public router | `backend/app/routers/public.py` | `backend/tests/test_api_flow.py` | ✅ IMPLEMENTED & TESTED | — |
| APP-16 | Layanan gambar (upload, validasi, resize) | Backend — images service | `backend/app/services/images.py` | `backend/tests/test_api_flow.py` S2 — berkas rusak (terpotong, bukan gambar, kosong, skrip, terlalu besar, EXIF dibuang) | ✅ IMPLEMENTED & TESTED | — |
| APP-17 | Migrasi database (Alembic + SQLAlchemy 2) | Backend — ORM/migrations | `backend/alembic/` | Test API menggunakan SQLite in-memory/lokal | 🟡 IMPLEMENTED | Hanya diuji dengan SQLite; PostgreSQL produksi belum diuji |
| APP-18 | Perlindungan berkas besar & ekstensi tidak valid | Backend — images service | `backend/app/services/images.py` | `backend/tests/test_api_flow.py` S2 | ✅ IMPLEMENTED & TESTED | — |
| APP-19 | 38 endpoint REST tersedia dan terdokumentasi | Backend — semua router | `backend/app/routers/auth.py`, `dishes.py`, `curation.py`, `publish.py`, `public.py` | 56/56 tes pytest (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | — |

---

## B. Persyaratan AI

| ID | Persyaratan Proposal | Komponen | Lokasi Source Code | Bukti Pengujian | Status | Kekurangan |
|----|---------------------|----------|--------------------|-----------------|--------|------------|
| AI-01 | Model CNN klasifikasi gambar kuliner | AI pipeline — CNN | `AI/cnn.py`, `AI/common.py`, `AI/features.py` | `AI/tests/test_pipeline.py` — data SINTETIS SMOKE (geometri bukan kuliner), 20/20 lulus | 🟡 IMPLEMENTED | Belum ada data kuliner nyata; tidak ada angka akurasi/F1 nyata |
| AI-02 | Model SVM klasifikasi gambar kuliner | AI pipeline — SVM | `AI/features.py` (ekstraksi fitur), `AI/` (train_svm.py) | `AI/tests/test_pipeline.py` — data SINTETIS SMOKE | 🟡 IMPLEMENTED | Idem AI-01 |
| AI-03 | Dataset foto kuliner per kategori | Dataset | `AI/dataset/raw/<slug>/`, `AI/dataset/manifest.template.csv`, `AI/MANIFEST_SPEC.md` | — | 🔵 WAITING GROUP | Hanya template manifest + spec; BELUM ada foto kuliner nyata; menunggu kelompok |
| AI-04 | Kategori hidangan final (≥3 kelas) | Config | `config/categories.json` | `AI/tests/test_dataset_tools.py`, `backend/tests/` | ✅ CONFIGURED & FINALIZED | 3 kelas final disetujui 22 Nov 2026: Nasi Kuning Samarinda (0), Ayam Cincane (1), Amplang Samarinda (2); provisional: false |
| AI-05 | Pelatihan model (train_cnn, train_svm) | AI scripts | `AI/train_cnn.py`, `AI/train_svm.py` | `AI/tests/test_dataset_tools.py` + `test_pipeline.py` SMOKE | 🟡 IMPLEMENTED | Belum pernah dijalankan dengan data nyata |
| AI-06 | Evaluasi model (akurasi, F1, confusion matrix) | AI scripts | `AI/evaluate.py`, `AI/run_experiment.py` | `AI/tests/test_pipeline.py` SMOKE | 🟡 IMPLEMENTED | Tidak ada angka evaluasi nyata (data SMOKE geometri) |
| AI-07 | Audit & laporan dataset | AI scripts | `AI/audit_dataset.py`, `AI/dataset_report.py` | `AI/tests/test_dataset_tools.py` | ✅ IMPLEMENTED & TESTED | Diuji dengan data sintetis; belum diuji dengan dataset kuliner nyata |
| AI-08 | Split dataset (train/val/test) | AI scripts | `AI/make_splits.py` | `AI/tests/test_dataset_tools.py` | ✅ IMPLEMENTED & TESTED | Idem AI-07 |
| AI-09 | Inisialisasi dataset dari manifest | AI scripts | `AI/init_dataset.py` | `AI/tests/test_dataset_tools.py` | ✅ IMPLEMENTED & TESTED | Idem AI-07 |
| AI-10 | Layanan inferensi AI (FastAPI port 8100) | AI service | `AI/service/app.py` | `AI/tests/test_pipeline.py` (import + init smoke) | 🟡 IMPLEMENTED | Belum diuji dengan model terlatih dari data nyata; belum ada integrasi E2E dengan backend utama |
| AI-11 | Dukungan bobot pralatih ImageNet (frozen/finetune) | AI pipeline | `AI/cnn.py`, `AI/train_cnn.py` | `AI/tests/test_pipeline.py` (frozen/finetune flags) | 🟡 IMPLEMENTED | Bobot pralatih belum diunduh; menunggu kelompok; flag `--weights-source` untuk dokumentasi |
| AI-12 | Normalisasi ImageNet (`--norm imagenet`) | AI pipeline | `AI/common.py`, `AI/cnn.py` | `AI/tests/test_pipeline.py` | ✅ IMPLEMENTED & TESTED | — |
| AI-13 | LLM — draft deskripsi hidangan (S01) | LLM service | `backend/app/services/llm.py`, `ai_client.py` | `backend/tests/test_llm.py` S01, `test_llm_providers.py` mock Anthropic+OpenAI | 🟡 IMPLEMENTED | Belum run nyata ke provider LLM (belum ada API key) |
| AI-14 | LLM — pemeriksaan fakta (S02) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S02 | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-15 | LLM — cek relevansi konteks kuliner (S03) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S03 | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-16 | LLM — percakapan multi-turn (S04, S05) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S04, S05 | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-17 | LLM — penolakan konteks di luar kuliner (S06–S07) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S06, S07 | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-18 | LLM — penolakan permintaan (S08) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S08 | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-19 | LLM — guardrail topik terlarang (S09, heuristik keyword) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S09 | 🟡 IMPLEMENTED | Heuristik keyword; belum divalidasi dengan LLM nyata |
| AI-20 | LLM — guardrail anti prompt-injection (S10) | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` S10 | 🟡 IMPLEMENTED | Idem AI-19 |
| AI-21 | LLM — min 2 fakta dalam output | LLM service | `backend/app/services/llm.py` | `backend/tests/test_llm.py` (guardrail min-fakta) | 🟡 IMPLEMENTED | Idem AI-13 |
| AI-22 | LLM — abstraksi provider (anthropic / openai_compatible / none) | LLM service | `backend/app/services/llm.py`, `ai_client.py` | `backend/tests/test_llm_providers.py` mock Anthropic + OpenAI-compatible | 🟡 IMPLEMENTED | Hanya mock HTTP; belum diuji ke endpoint nyata |
| AI-23 | Layanan AI gagal ditangani dengan baik (S3) | Backend + AI service | `backend/app/services/llm.py`, `backend/app/routers/` | `backend/tests/test_api_flow.py` S3 (503 tanpa model) + `test_chain_e2e.py` | ✅ IMPLEMENTED & TESTED | — |
| AI-24 | Prediksi AI dapat dikoreksi kurator (S4) | Backend — curation | `backend/app/routers/curation.py` | `backend/tests/test_api_flow.py` S4 (logika koreksi + pencatatan) | 🟡 IMPLEMENTED | Mock; belum ada model nyata untuk dikoreksi |

---

## C. Persyaratan Blockchain

| ID | Persyaratan Proposal | Komponen | Lokasi Source Code | Bukti Pengujian | Status | Kekurangan |
|----|---------------------|----------|--------------------|-----------------|--------|------------|
| BC-01 | Smart contract ERC-721 (NFT per karya kuliner) | Smart Contract | `blockchain/contracts/KatalogKuliner.sol` (Solidity 0.8.28, OpenZeppelin v5) | `blockchain/test/KatalogKuliner.test.js` 20/20 lulus; coverage 100% stmt/branch/func/line (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | Coverage tidak direproduksi di Antigravity |
| BC-02 | Kontrol peran kurator (`CURATOR_ROLE`, OpenZeppelin AccessControl) | Smart Contract | `blockchain/contracts/KatalogKuliner.sol` | `KatalogKuliner.test.js` tes role | ✅ IMPLEMENTED & TESTED | — |
| BC-03 | **Tes 1:** Mint sah oleh kurator kepada alamat kreator | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #1) | Lulus 20/20 (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | — |
| BC-04 | **Tes 2:** Mint tanpa peran ditolak (termasuk kreator sendiri) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #2) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-05 | **Tes 3:** Penerima tidak valid: alamat nol dan kontrak non-receiver ditolak | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #3) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-06 | **Tes 4:** Parameter tidak valid: workId kosong/terlalu panjang, URI kosong/terlalu panjang | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #4) | Lulus 20/20; custom errors: `EmptyWorkId`, `EmptyTokenURI`, `WorkIdTooLong`, `TokenURITooLong` | ✅ IMPLEMENTED & TESTED | — |
| BC-07 | **Tes 5:** ID karya duplikat ditolak, walau setelah token ditransfer | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #5) | Lulus 20/20; custom error: `WorkAlreadyIssued` | ✅ IMPLEMENTED & TESTED | — |
| BC-08 | **Tes 6:** Membaca metadata: tokenURI, getWork, tokenIdOfWork, isWorkIssued | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #6) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-09 | **Tes 7:** Pemilik setelah mint | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #7) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-10 | **Tes 8:** Transfer sah (ERC-721 standar) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #8) | Lulus 20/20; gas transfer ≈55.121 | ✅ IMPLEMENTED & TESTED | — |
| BC-11 | **Tes 9:** Transfer tanpa hak ditolak | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #9) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-12 | **Tes 10:** Transfer ke alamat nol ditolak | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #10) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-13 | **Tes 11:** Event WorkMinted benar (semua field: tokenId, workIdHash, workId, creator, curator, tokenURI) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #11) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-14 | **Tes 12:** Revert tidak mengubah state | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes #12) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-15 | Tes ERC-165 interface support | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes ERC-165) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-16 | Tes approval (approve, getApproved, setApprovalForAll) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes approval) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-17 | Tes immutabilitas (tokenURI tidak bisa diubah) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes immutabilitas) | Lulus 20/20 | ✅ IMPLEMENTED & TESTED | — |
| BC-18 | Tes gas (mint ≈266.181, transfer ≈55.121 — Hardhat lokal) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` (tes gas) | Lulus 20/20; catatan: angka Hardhat lokal, bukan Sepolia | ✅ IMPLEMENTED & TESTED | Angka gas Sepolia nyata belum diketahui |
| BC-19 | Custom errors kontrak (7 error) | Smart Contract | `blockchain/contracts/KatalogKuliner.sol` | Tercakup dalam tes #2–#6 | ✅ IMPLEMENTED & TESTED | — |
| BC-20 | Fungsi `totalIssued()` | Smart Contract | `blockchain/contracts/KatalogKuliner.sol` | Tercakup dalam tes KatalogKuliner | ✅ IMPLEMENTED & TESTED | — |
| BC-21 | Coverage 100% (stmt/branch/func/line) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` | Dilaporkan lokal dengan solidity-coverage | ✅ IMPLEMENTED & TESTED | Tidak direproduksi di Antigravity |
| BC-22 | EvidenceTools: `record-tx` dan `preflight` | Blockchain scripts | `blockchain/scripts/record-tx.js`, `blockchain/lib/record-tx.js`, `blockchain/scripts/preflight-sepolia.js`, `blockchain/lib/preflight.js` | `blockchain/test/EvidenceTools.test.js` 8/8 lulus | ✅ IMPLEMENTED & TESTED | — |
| BC-23 | Backend verifikasi on-chain (chainId, kontrak, event WorkMinted) | Backend — chain service | `backend/app/services/chain.py` (web3.py) | `backend/tests/test_chain_e2e.py` S1, S5 | ✅ IMPLEMENTED & TESTED | Memerlukan node Hardhat lokal untuk E2E |
| BC-24 | Deployment ke Sepolia testnet | Blockchain scripts | `blockchain/scripts/deploy.js`, `blockchain/hardhat.config.js` (chainId 11155111) | Preflight offline FAIL (SEPOLIA_RPC_URL belum diisi) | 🔵 WAITING GROUP | Menunggu: RPC URL, DEPLOYER_PRIVATE_KEY (akun latihan), persetujuan eksplisit kelompok |
| BC-25 | Kontrak bytecode di bawah batas EIP-170 (24.576 byte) | Smart Contract | `blockchain/contracts/KatalogKuliner.sol` | Bytecode: 7.214 byte — terverifikasi dari artefak kompilasi | ✅ IMPLEMENTED & TESTED | — |
| BC-26 | MetaMask asli dengan kontrak Sepolia | Frontend | `frontend/src/` (ethers v6) | — | 🔵 WAITING GROUP | Bergantung pada BC-24; belum bisa diuji sebelum deploy Sepolia |

---

## D. Persyaratan IPFS

| ID | Persyaratan Proposal | Komponen | Lokasi Source Code | Bukti Pengujian | Status | Kekurangan |
|----|---------------------|----------|--------------------|-----------------|--------|------------|
| IPFS-01 | Upload foto ke IPFS (provider lokal, CIDv1 raw sha2-256) | Backend — ipfs service | `backend/app/services/ipfs.py` | `backend/tests/test_ipfs_providers.py` — provider lokal ✅ unit tested | ✅ IMPLEMENTED & TESTED | Provider lokal hanya untuk dev; bukan IPFS publik |
| IPFS-02 | Upload foto ke IPFS (Kubo node) | Backend — ipfs service | `backend/app/services/ipfs.py` | `backend/tests/test_ipfs_providers.py` — Kubo mock (server HTTP tiruan lokal) | 🟡 IMPLEMENTED | Hanya mock; belum diuji ke Kubo node nyata; menunggu IPFS_KUBO_API_URL dari kelompok |
| IPFS-03 | Upload foto ke IPFS (Pinata) | Backend — ipfs service | `backend/app/services/ipfs.py` | `backend/tests/test_ipfs_providers.py` — Pinata mock | 🟡 IMPLEMENTED | Hanya mock; belum diuji ke Pinata nyata; menunggu IPFS_PINATA_JWT dari kelompok |
| IPFS-04 | Upload metadata JSON ke IPFS (schema: `katalog-kuliner/metadata/v1`) | Backend — metadata service | `backend/app/services/metadata.py`, `ipfs.py` | `backend/tests/test_api_flow.py` + `test_chain_e2e.py` S1 | ✅ IMPLEMENTED & TESTED | Diuji dengan provider lokal / mock |
| IPFS-05 | Pin konten IPFS | Backend — ipfs service | `backend/app/services/ipfs.py` | `backend/tests/test_ipfs_providers.py` (mock pin status) | 🟡 IMPLEMENTED | Hanya mock; pin nyata tergantung provider yang dipilih kelompok |
| IPFS-06 | Verifikasi keaslian: sha256 foto + pin status (`/api/verify`) | Backend — public router | `backend/app/routers/public.py` | `backend/tests/test_api_flow.py`; E2E Playwright halaman Verify | ✅ IMPLEMENTED & TESTED | — |
| IPFS-07 | Skenario media IPFS hilang/berubah (S6): foto berubah, foto tidak terjangkau, metadata terpisah | Backend — ipfs + chain | `backend/app/services/ipfs.py`, `chain.py` | `backend/tests/test_chain_e2e.py` S6 | ✅ IMPLEMENTED & TESTED | — |
| IPFS-08 | Pemisahan CID foto dan CID metadata | Backend — ipfs + metadata service | `backend/app/services/ipfs.py`, `metadata.py` | `backend/tests/test_chain_e2e.py` S6 (foto + metadata terpisah) | ✅ IMPLEMENTED & TESTED | — |

---

## E. Persyaratan Pengujian

| ID | Persyaratan Proposal | Komponen | Lokasi Source Code | Bukti Pengujian | Status | Kekurangan |
|----|---------------------|----------|--------------------|-----------------|--------|------------|
| TEST-01 | ≥20 tes otomatis smart contract (proposal: ≥12 wajib bernomor 1-12) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` | 20/20 lulus — termasuk semua 12 kategori wajib + tes tambahan (role, ERC-165, approval, immutabilitas, gas) | ✅ IMPLEMENTED & TESTED | — |
| TEST-02 | Coverage smart contract ≥80% (tercapai 100%) | Smart Contract Tests | `blockchain/test/KatalogKuliner.test.js` | 100% stmt/branch/func/line (dilaporkan solidity-coverage lokal) | ✅ IMPLEMENTED & TESTED | Tidak direproduksi di Antigravity |
| TEST-03 | 8 tes EvidenceTools (record-tx + preflight) | Smart Contract Tests | `blockchain/test/EvidenceTools.test.js` | 8/8 lulus (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | — |
| TEST-04 | 56 tes backend pytest (5 file tes) | Backend Tests | `backend/tests/test_api_flow.py`, `test_chain_e2e.py`, `test_ipfs_providers.py`, `test_llm.py`, `test_llm_providers.py` | 56/56 lulus (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | Tidak direproduksi di Antigravity; LLM/IPFS hanya mock |
| TEST-05 | **S1:** Alur sukses penuh (kreator→kurator→IPFS→mint kontrak nyata→published→verify→transfer) | Backend Integration Tests | `backend/tests/test_chain_e2e.py` S1 | Lulus — node Hardhat lokal aktif | ✅ IMPLEMENTED & TESTED | Memerlukan Hardhat lokal; tidak direproduksi di Antigravity |
| TEST-06 | **S2:** Berkas rusak (terpotong, bukan gambar, kosong, skrip, terlalu besar, EXIF dibuang) | Backend Tests | `backend/tests/test_api_flow.py` S2 | Lulus | ✅ IMPLEMENTED & TESTED | — |
| TEST-07 | **S3:** Layanan/model AI gagal (503 tanpa model) | Backend Tests | `backend/tests/test_api_flow.py` S3 + `test_chain_e2e.py` | Lulus | ✅ IMPLEMENTED & TESTED | — |
| TEST-08 | **S4:** Prediksi dikoreksi (logika koreksi + pencatatan, mock) | Backend Tests | `backend/tests/test_api_flow.py` S4 | Lulus (mock — belum ada model nyata) | 🟡 IMPLEMENTED | Mock; belum divalidasi dengan model AI nyata |
| TEST-09 | **S5:** Transaksi ditolak/jaringan salah (abort→approved, wrong_network, tx revert→failed→retry→published) | Backend Integration Tests | `backend/tests/test_chain_e2e.py` S5 | Lulus | ✅ IMPLEMENTED & TESTED | — |
| TEST-10 | **S6:** Media IPFS hilang/berubah (changed + unreachable, foto + metadata terpisah) | Backend Integration Tests | `backend/tests/test_chain_e2e.py` S6 | Lulus | ✅ IMPLEMENTED & TESTED | — |
| TEST-11 | 20 tes AI pipeline (data SINTETIS SMOKE) | AI Tests | `AI/tests/test_dataset_tools.py`, `AI/tests/test_pipeline.py` | 20/20 lulus (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | Data SMOKE geometri sintetis; tidak ada angka evaluasi kuliner nyata |
| TEST-12 | Tes AI — frozen/finetune modes | AI Tests | `AI/tests/test_pipeline.py` | Lulus (data sintetis) | ✅ IMPLEMENTED & TESTED | Idem TEST-11 |
| TEST-13 | Tes AI — `--norm imagenet` | AI Tests | `AI/tests/test_pipeline.py` | Lulus | ✅ IMPLEMENTED & TESTED | — |
| TEST-14 | 49 tes E2E Playwright (frontend) | Frontend Tests | `frontend/e2e/` (Playwright) | 49/49 lulus (dilaporkan lokal, wallet shim ke akun Hardhat terbuka) | ✅ IMPLEMENTED & TESTED | Bukan MetaMask asli; tidak direproduksi di Antigravity |
| TEST-15 | Tes LLM: 10 skenario (S01–S10) + guardrail | Backend Tests | `backend/tests/test_llm.py`, `test_llm_providers.py` | Lulus dengan mock provider | 🟡 IMPLEMENTED | Hanya mock HTTP tiruan; belum divalidasi dengan API LLM nyata |
| TEST-16 | Tes IPFS: Kubo + Pinata (mock) | Backend Tests | `backend/tests/test_ipfs_providers.py` | Lulus dengan mock | 🟡 IMPLEMENTED | Hanya mock; belum diuji ke layanan IPFS nyata |
| TEST-17 | Usability test (3 relawan, 3 tugas per orang) | Usability | `docs/USABILITY_TEST_TEMPLATE.md` | BELUM DILAKSANAKAN | 🔵 WAITING GROUP | Menunggu 3 relawan pengguna akhir dari kelompok |
| TEST-18 | Build frontend sukses (`npm run build`) | Frontend Build | `frontend/` (Vite 5) | Build sukses (dilaporkan lokal) | ✅ IMPLEMENTED & TESTED | Tidak direproduksi di Antigravity |
| TEST-19 | Deployment Sepolia: preflight online + verifikasi post-deploy | Blockchain Scripts | `blockchain/scripts/preflight-sepolia.js`, `blockchain/lib/preflight.js` | Preflight offline: FAIL (SEPOLIA_RPC_URL kosong, DEPLOYER_PRIVATE_KEY kosong) | 🔵 WAITING GROUP | Menunggu RPC + akun latihan + persetujuan kelompok |

---

## Ringkasan Status

| Bagian | ✅ IMPLEMENTED & TESTED | 🟡 IMPLEMENTED | 🔵 WAITING GROUP | ❌ NOT IMPLEMENTED | ⚪ NOT VERIFIED |
|--------|------------------------|---------------|-----------------|------------------|-----------------| 
| A. Aplikasi (19 persyaratan) | 17 | 2 | 0 | 0 | 0 |
| B. AI (24 persyaratan) | 7 | 15 | 2 | 0 | 0 |
| C. Blockchain (26 persyaratan) | 22 | 0 | 4 | 0 | 0 |
| D. IPFS (8 persyaratan) | 5 | 3 | 0 | 0 | 0 |
| E. Pengujian (19 persyaratan) | 12 | 4 | 3 | 0 | 0 |
| **Total (96 persyaratan)** | **63** | **24** | **9** | **0** | **0** |

---

## Hal yang Belum Tersedia / Tidak Diklaim

> [!CAUTION]
> Hal-hal berikut TIDAK ada dan TIDAK diklaim dalam matriks ini:

1. **Dataset kuliner nyata** — Hanya template manifest; tidak ada foto kuliner berizin
2. **Angka AI nyata (akurasi/F1)** — Semua tes AI menggunakan data geometri sintetis (SMOKE), bukan foto kuliner
3. **Run LLM nyata** — Belum ada API key; semua skenario LLM diuji dengan mock HTTP tiruan lokal
4. **IPFS Kubo/Pinata nyata** — Hanya mock; belum ada koneksi ke node atau layanan nyata
5. **Deployment Sepolia** — Kode siap; eksekusi menunggu RPC URL, akun latihan, persetujuan kelompok
6. **MetaMask asli** — E2E menggunakan wallet shim ke akun Hardhat terbuka
7. **Usability test nyata** — Template tersedia; eksekusi menunggu 3 relawan
8. **Reproduksi tes di Antigravity** — Node.js dan Python tidak tersedia di sandbox Antigravity; semua angka lulus berasal dari lingkungan pengembang lokal

---

## Ketergantungan yang Harus Diselesaikan Kelompok

| # | Kebutuhan | Blokir |
|---|-----------|--------|
| 1 | ~~Kategori kuliner final (config/categories.json)~~ | **SELESAI (22 Nov 2026)**: Disetujui 3 kelas (0: Nasi Kuning, 1: Ayam Cincane, 2: Amplang) |
| 2 | Dataset foto kuliner berizin | AI-01, AI-02, AI-05, AI-06, TEST-11 |
| 3 | Bobot pralatih ImageNet (opsional) | AI-11 |
| 4 | API key LLM (anthropic / openai_compatible) | AI-13–AI-24, TEST-15 |
| 5 | Provider IPFS (Kubo URL atau Pinata JWT) | IPFS-02, IPFS-03, IPFS-05, TEST-16 |
| 6 | RPC Sepolia (SEPOLIA_RPC_URL = https://…) | BC-24, TEST-19 |
| 7 | Wallet latihan deployer (akun BARU, ETH testnet dari faucet) | BC-24 |
| 8 | Persetujuan eksplisit deployment Sepolia dari kelompok | BC-24, BC-26 |
| 9 | 3 relawan usability | TEST-17 |

> [!IMPORTANT]
> **Urutan ketergantungan:** Kategori final → Dataset → Training → Evaluasi → (paralel) Deploy Sepolia → MetaMask asli
