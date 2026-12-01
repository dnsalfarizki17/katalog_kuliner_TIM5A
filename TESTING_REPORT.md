# TESTING REPORT — Katalog Kuliner Lokal (P7)

> **Sumber bukti:** Semua angka tes di bawah ini **dilaporkan oleh handover Claude 2026-11-20** dan berasal dari eksekusi di lingkungan pengembang lokal (Linux, Python 3.13, Node 22, PyTorch 2.15 CPU, Hardhat lokal). Angka-angka tersebut **belum direproduksi ulang di lingkungan Antigravity** karena Node.js dan Python tidak tersedia di PATH sandbox Antigravity.
>
> Label **[Handover Claude]** = dilaporkan dari sesi Claude sebelumnya. Label **[Diverifikasi Antigravity]** = dikonfirmasi ulang dengan membaca file kode sumber di sesi ini.

## 1a. Audit ulang workspace (2026-11-24)

| Suite | Hasil yang dijalankan pada sesi ini |
|---|---|
| Smart Contract | **28/28 lulus** di Hardhat lokal |
| Frontend wallet | **7/7 lulus** untuk chain ID, perpindahan jaringan, pengecekan role sebelum mint, dan watchAsset |
| Frontend build | Sukses (`vite build`, 197 modules) |
| Backend | Tidak berjalan: `fastapi` tidak tersedia pada interpreter aktif |
| AI | 11 lulus, 3 gagal, 6 error; tes CNN/evaluasi terhambat `torch` tidak tersedia |
| Sepolia / MetaMask asli / IPFS publik | Tidak diuji dan tidak ada transaksi/panggilan Sepolia |

Angka AI/backend di bawah ini merupakan baseline terdahulu, bukan hasil run sesi ini. Tes AI yang gagal karena modul hilang tidak membuktikan kegagalan fungsional pipeline.

---

## 1. Ringkasan Eksekusi Tes

| Suite | Perintah | File Tes | Hasil |
|---|---|---|---|
| Smart Contract | `cd blockchain && npx hardhat test` | `KatalogKuliner.test.js` + `EvidenceTools.test.js` | **28/28 lulus** [Handover Claude] |
| Coverage Kontrak | `npx hardhat coverage` | — | **100% stmt / branch / func / line** [Handover Claude] |
| Backend pytest (API + integrasi) | `cd backend && python -m pytest tests/` | `test_api_flow.py`, `test_chain_e2e.py`, `test_ipfs_providers.py`, `test_llm_providers.py`, `test_llm.py` | **56/56 lulus** [Handover Claude] |
| AI pytest (data sintetis SMOKE) | `python -m pytest AI/tests/` | `test_pipeline.py`, `test_dataset_tools.py` | **20/20 lulus** [Handover Claude] |
| Frontend build | `npm run build` | — | **Sukses** [Handover Claude] |
| E2E Playwright (stack nyata lokal) | `python run_e2e.py` | `e2e/` | **49/49 pemeriksaan lulus** [Handover Claude] |
| Migrasi Alembic | `alembic upgrade head / downgrade base / upgrade head` | — | **Sukses** (SQLite) [Handover Claude] |

---

## 1b. Eksekusi Verifikasi Lokal Antigravity (2026-11-20)

| Komponen | Status Eksekusi | Keterangan / Bukti |
|---|---|---|
| **Pemeriksaan Keamanan** | ✅ **3/3 LULUS** | `.env` tidak ada di root repo; `.gitignore` mencakup `.env`; tidak ditemukan pola credential/private key pada file kode sumber. |
| **Pemeriksaan Git** | ⚠️ Terlacak di Disk | Folder `.git` utuh (7 commit, HEAD `5ebc730`), namun binary `git` belum masuk di PATH Windows host. |
| **Runtime Node.js & npm** | ❌ Belum Terpasang | `node` dan `npm` tidak ditemukan di PATH sistem. |
| **Runtime Python** | ❌ Alias Tidak Aktif | Alias WindowsApps terdeteksi (`python.exe` 0-byte stub), namun OS menolak eksekusi (`The file cannot be accessed by the system`). |
| **Smart Contract Test** | ⚪ Dilewati (Skipped) | Menunggu instalasi Node.js dan `cd blockchain && npm ci`. |
| **Sepolia Preflight (Offline)** | ⚪ Dilewati (Skipped) | Menunggu `blockchain/node_modules`. |
| **Backend Test (Pytest)** | ⚪ Dilewati (Skipped) | Menunggu Python 3.11 dan pembuatan `.venv`. |
| **AI Test (Pytest)** | ⚪ Dilewati (Skipped) | Menunggu Python 3.11 dan `.venv`. |
| **Frontend Build** | ⚪ Dilewati (Skipped) | Menunggu Node.js dan `cd frontend && npm ci`. |
| **Log Hasil Verifikasi** | 📄 Tersimpan | Bukti eksekusi: `scripts/verify_result_20261120_210045.txt`. |

---

## 2. Smart Contract — 28 Tes

### 2a. KatalogKuliner.test.js — 20 tes [Diverifikasi Antigravity]

#### 12 Tes Wajib Proposal (bernomor 1–12)

| # | Nama Tes | Kelompok | Deskripsi |
|---|---|---|---|
| 1 | `mint sah oleh kurator kepada alamat kreator` | mint | Kurator sah → token diterima kreator, `totalIssued` bertambah |
| 2 | `mint tanpa peran ditolak` | mint | Akun tanpa role CURATOR → `AccessControlUnauthorizedAccount` |
| 3 | `penerima tidak valid: alamat nol dan kontrak non-receiver ditolak` | mint | ZeroAddress → `InvalidCreator`; kontrak non-receiver → `ERC721InvalidReceiver` |
| 4 | `parameter tidak valid: workId kosong/terlalu panjang, URI kosong/terlalu panjang` | mint | Validasi batas: kosong → `EmptyWorkId`/`EmptyTokenURI`; >64 karakter → `WorkIdTooLong`; >512 → `TokenURITooLong`; tepat batas diterima |
| 5 | `ID karya duplikat ditolak, walau setelah token ditransfer` | mint | workId yang sudah ada → `WorkAlreadyIssued` bahkan setelah transfer kepemilikan |
| 6 | `membaca metadata: tokenURI, getWork, tokenIdOfWork, isWorkIssued` | pembacaan | Semua fungsi baca mengembalikan nilai benar; token tak ada → revert |
| 7 | `pemilik setelah mint = kreator (bukan kurator); token ID berurutan dari 1` | pembacaan | Kurator tidak menerima token; ID dimulai dari 1, berurutan |
| 8 | `transfer sah oleh pemilik; ID karya & kreator asli tetap tercatat` | transfer | Atribusi kreator dan URI tidak berubah walau token pindah tangan |
| 9 | `transfer tanpa hak ditolak (bukan pemilik, bukan kurator, bukan admin)` | transfer | `ERC721InsufficientApproval` untuk pihak ketiga, kurator, dan admin |
| 10 | `transfer ke alamat nol ditolak` | transfer | ZeroAddress sebagai tujuan transfer → `ERC721InvalidReceiver` |
| 11 | `event WorkMinted dan Transfer(0x0 → kreator) benar` | event & atomisitas | Argumen event diverifikasi lengkap termasuk keccak256(workId) |
| 12 | `revert tidak mengubah state (counter, mapping, saldo, token ID berikutnya)` | event & atomisitas | State sebelum = state sesudah revert; token ID berikutnya tidak terlewat |

#### 8 Tes Pendukung Tambahan

| Nama Tes | Kelompok | Deskripsi |
|---|---|---|
| `memberi role kurator awal dan admin; nama/simbol benar` | deployment & role | Verifikasi setup awal, nama `"Katalog Kuliner Lokal"`, simbol `"KKL"` |
| `menolak admin alamat nol dan boleh tanpa kurator awal` | deployment & role | ZeroAddress admin → revert; kurator ZeroAddress → tidak mendapat role |
| `admin dapat memberi dan mencabut role kurator` | deployment & role | `grantRole` / `revokeRole` berfungsi; akses naik/turun sesuai |
| `mendukung interface ERC-165: ERC721, ERC721Metadata, AccessControl` | pembacaan | `supportsInterface` mengembalikan `true`/`false` yang benar |
| `approval berfungsi sesuai ERC-721 dan transfer oleh approved sah` | transfer | Pihak yang di-approve boleh transfer; approval dihapus setelah transfer |
| `event Transfer pada transfer sah` | event & atomisitas | Event `Transfer` diterima dengan argumen benar |
| `tidak ada fungsi untuk mengubah URI/ID setelah mint (immutabilitas)` | event & atomisitas | ABI tidak mengandung `set*/update*/burn*` (kecuali `setApprovalForAll`) |
| `gasUsed mint dan transfer tercatat` | event & atomisitas | Mencetak gas aktual ke konsol; kedua nilai > 0 |

**Coverage:** 100% statements / branches / functions / lines (pengecualian: kode library OpenZeppelin). Tidak ada baris tak tercakup.

**Gas (Hardhat lokal, bukan Sepolia):**

| Operasi | Gas |
|---|---|
| `mint` | ≈ 266.181 |
| `transferFrom` | ≈ 55.121 |

### 2b. EvidenceTools.test.js — 8 tes [Diverifikasi Antigravity]

| # | Nama Tes | Suite | Deskripsi |
|---|---|---|---|
| 1 | `mencatat deploy, mint, dan transfer: jenis, gasUsed sama dengan receipt, event ter-decode` | record-tx | `recordTx` menghasilkan `kind`, `gasUsed`, `status`, `chainId`, `events`, `explorerUrl` yang benar |
| 2 | `menolak hash tidak valid dan transaksi yang tidak ada` | record-tx | Hash pendek → "tidak valid"; hash valid tapi tidak ada → "tidak ditemukan" |
| 3 | `appendEvidence idempoten per txHash` | record-tx | Duplikat txHash tidak ditambahkan; entri baru menambah hitungan |
| 4 | `konfigurasi kosong → gagal pada RPC dan kunci, tanpa menyentuh jaringan` | Preflight Sepolia | Variabel wajib kosong → `ok: false`; pemeriksaan online = warn |
| 5 | `konfigurasi sah → lolos offline; kunci dan URL RPC tidak muncul pada keluaran` | Preflight Sepolia | Private key & API key tidak bocor dalam JSON output |
| 6 | `menolak RPC http, kunci salah format, dan alamat kurator tidak valid` | Preflight Sepolia | Validasi format: harus HTTPS, private key valid, alamat checksum |
| 7 | `online: mendeteksi jaringan salah (RPC lokal 31337 vs Sepolia)` | Preflight Sepolia | chainId tidak cocok → `ok: false`, detail "jaringan salah" |
| 8 | `online: saldo nol → gagal; saldo cukup → lolos dengan estimasi gas > 0` | Preflight Sepolia | Simulasi dana deployer, estimasi gas deploy > 1.000.000 |

---

## 3. Backend pytest — 56 Tes

> **Catatan:** Jumlah 56 mencakup ekspansi dari `@pytest.mark.parametrize`. Beberapa tes (misalnya `test_kubo_failures_become_ipfs_unavailable` dan `test_service_failures_raise_llmerror_without_leaking_key`) menghasilkan beberapa kasus uji melalui parametrize.

| File | Tes (definisi) | Tes (expanded) | Konten |
|---|---|---|---|
| `test_api_flow.py` | 8 | ~8 | Alur API: registrasi/login, role enforcement, wallet sig, upload validasi, submit, state machine kurasi, AI unavailable, AI HTTP client |
| `test_chain_e2e.py` | 11 | ~11 | Integrasi dengan node Hardhat nyata: deploy, 6 skenario integrasi, IPFS unavailable, publish tanpa wallet |
| `test_ipfs_providers.py` | 10 | ~14 | CID local, Kubo upload/retrieve, Kubo failures (4 mode parametrize), Kubo invalid CID, Kubo down, Pinata credentials, Pinata JWT, Pinata error, provider tak dikenal |
| `test_llm_providers.py` | 7 | ~15 | Anthropic request shape, OpenAI-compatible shape, service failures (2×4 mode parametrize), empty choices, not-configured variants (parametrize) |
| `test_llm.py` | 6 | ~8 | 10 skenario coverage check, runner dry-run, not-configured message, insufficient facts, context versions, forbidden topics, model refusal, prompt injection |
| **Total** | **42** | **~56** | |

### 6 Skenario Integrasi (dari test_chain_e2e.py)

| # | Skenario | Nama Tes | Deskripsi |
|---|---|---|---|
| 1 | **Alur sukses penuh** | `test_scenario1_success_full_flow_then_verify_and_transfer` | IPFS local pin → mint → verifikasi event on-chain → transfer → pemilik berubah, kreator tercatat tetap. Juga dijalankan via E2E browser (bagian B–D, wallet shim ke akun Hardhat terbuka). |
| 2 | **Berkas rusak / tidak valid** | `test_upload_validation_corrupt_nonimage_and_exif_stripped` | File terpotong, bukan gambar, kosong, skrip, ukuran berlebih — semua ditolak. EXIF metadata otomatis dibuang. |
| 3 | **Layanan/model AI gagal** | `test_ai_unavailable_is_handled_and_prediction_correction_logged`, `test_ai_http_client_handles_down_service`, `test_service_503_without_models_then_real_inference` | Backend menangani AI service turun / tanpa checkpoint dengan pesan jelas; tidak ada prediksi palsu yang lolos. |
| 4 | **Prediksi dikoreksi kurator** | `test_ai_unavailable_is_handled_and_prediction_correction_logged` | Memakai **prediksi mock** berlabel `service_mode=mock`. Hanya menguji logika koreksi dan pencatatan, **bukan akurasi model nyata**. |
| 5 | **Transaksi ditolak / jaringan salah** | `test_scenario5_user_rejects_or_wrong_network_returns_to_approved`, `test_reverted_tx_is_failed_never_published`, `test_wrong_network_rpc_detected`, `test_tx_for_other_work_is_rejected_as_mismatch` | Transaksi revert → status `failed`, tidak pernah `published`; chainId salah → error terdeteksi; txHash karya lain → ditolak. |
| 6 | **Media IPFS hilang/berubah** | `test_scenario6_ipfs_media_changed_or_missing_detected`, `test_scenario6_photo_media_changed_or_missing_detected` | Provider `local`: status `changed` dan `unreachable` terdeteksi; bukti on-chain tetap terbaca terpisah dari media. |

**Tes integrasi tambahan:**
- Kreator tidak dapat menggunakan API kurator (403, diuji via HTTP langsung + E2E)
- Kurator tidak dapat mendaftarkan diri sendiri
- Replay tanda tangan wallet ditolak; tx hash tidak dapat dipakai ulang
- RPC mati → 503, status tidak berubah
- IPFS mati → 503, karya tetap `approved`
- Publish gagal tanpa wallet terdaftar

> **IPFS & LLM diuji dengan server HTTP tiruan lokal**, bukan layanan nyata (Kubo/Pinata/Anthropic/OpenAI). Lihat bagian 6 untuk keterbatasan.

---

## 4. AI pytest — 20 Tes (Data Sintetis SMOKE)

> ⚠️ **PENTING — AI SMOKE bukan evaluasi model nyata:**
> Semua tes AI menggunakan **data sintetis geometri** (gambar kotak, lingkaran berwarna yang dibuat otomatis oleh `AI/tests/synthetic.py`). Data ini **bukan gambar kuliner**. Angka-angka di bawah hanya membuktikan bahwa kode berjalan benar secara logis, bukan bahwa model memiliki akurasi tertentu pada data nyata.

| File | Tes (definisi) | Konten |
|---|---|---|
| `test_pipeline.py` | 13 | Pipeline CNN+SVM, frozen vs fine-tune, checkpoint, evaluasi, service 503, norm imagenet |
| `test_dataset_tools.py` | 7 | Audit dataset, split anti-leakage, near-duplicate detection, manifest-only, dataset report |
| **Total** | **20** | |

**Cakupan tes AI per kategori:**

| Kategori | Tes |
|---|---|
| Audit dataset (lisensi, path, label, near-duplicate) | `test_audit_catches_problems`, `test_audit_flags_exact_duplicate_with_conflicting_labels`, `test_unknown_license_unsafe_path_and_folder_mismatch`, `test_near_duplicate_with_different_label_is_error`, `test_manifest_only_mode_needs_no_photos` |
| Split anti-leakage berbasis grup | `test_split_group_leakage_free_min_test_and_deterministic`, `test_split_fails_loudly_when_test_requirement_impossible`, `test_train_scripts_never_read_test_images`, `test_session_spanning_classes_stays_in_one_split_without_leak` |
| Frozen vs fine-tune eksperimen | `test_frozen_requires_local_pretrained_weights`, `test_frozen_vs_finetune_experiment_wiring_with_random_init_weights` |
| Norm imagenet | `test_imagenet_norm_rejected_for_scratch` |
| Checkpoint & evaluasi | `test_checkpoint_reload_and_evaluation_outputs`, `test_evaluate_refuses_stale_checkpoint_after_resplit`, `test_evaluate_refuses_small_test_set` |
| AI service | `test_service_503_without_models_then_real_inference`, `test_service_rejects_checkpoint_with_mismatched_classes` |
| Dataset tools | `test_header_only_manifest_is_rejected_and_init_creates_structure`, `test_vectorised_near_duplicate_matches_bruteforce`, `test_dataset_report_filled_from_real_files_and_marks_unknowns` |

---

## 5. Frontend & E2E Playwright — 49 Pemeriksaan

### 5a. Frontend Build
- `npm run build` berhasil tanpa error. [Handover Claude]

### 5b. E2E Playwright (49/49 pemeriksaan) [Handover Claude]

**Lingkungan:** Stack nyata lokal (Backend FastAPI + Node Hardhat + AI service), wallet shim EIP-1193 ke akun Hardhat terbuka (bukan MetaMask asli).

**Cakupan pemeriksaan E2E:**

| Kategori | Pemeriksaan |
|---|---|
| Navigasi & galeri | Filter kategori, pencarian, pesan kosong, landing page |
| Detail & bukti | Halaman detail hidangan, semua field verifikasi (Token ID, pemilik, kreator, kontrak, CID, token URI, chain ID, status, tx hash, gasUsed) |
| Alur kreator | Upload, submit, state machine kurasi (B–D) |
| Role enforcement | Kreator tidak dapat mengakses panel kurator (403 via browser + HTTP) |
| Wallet | Tolak di wallet, chainId salah, wallet terputus → kembali ke `Disetujui` |
| Responsivitas | Tanpa scroll horizontal pada lebar 390px (mobile) |
| Kualitas konsol | Tanpa error JavaScript di konsol browser |

---

## 6. Keterbatasan & Yang Belum Dilakukan

> Bagian ini mencantumkan hal-hal yang **tidak boleh dianggap sudah diuji atau lulus**.

| # | Area | Status | Keterangan |
|---|---|---|---|
| 1 | **Evaluasi AI nyata (CNN, SVM, frozen vs fine-tune)** | ❌ Belum ada | Tidak ada dataset kuliner nyata. Tes AI hanya memverifikasi logika kode dengan data sintetis geometri. Tidak ada angka accuracy, F1, atau confusion matrix dari data nyata. |
| 2 | **LLM nyata & 10 skenario LLM** | ❌ Belum dijalankan | Tidak ada API key Anthropic/OpenAI. Tes LLM hanya menggunakan server HTTP tiruan lokal yang mensimulasikan respons. Guardrail diuji, bukan output model nyata. |
| 3 | **IPFS Kubo & Pinata nyata** | ❌ Belum diuji | `test_ipfs_providers.py` menggunakan server HTTP tiruan (`respx`/`httpx mock`). Tidak ada koneksi ke daemon Kubo atau API Pinata sungguhan. |
| 4 | **Deployment Sepolia** | ❌ Belum dilakukan | Skrip deploy siap (`deploy.js`, `preflight-sepolia.js`, `record-tx.js`). Semua gas & transaksi di laporan ini berasal dari **Hardhat lokal (chainId 31337)**, bukan Sepolia. |
| 5 | **MetaMask asli** | ❌ Belum diuji | E2E menggunakan shim EIP-1193 ke akun Hardhat terbuka. Perubahan akun/jaringan dalam MetaMask asli perlu diuji manual. |
| 6 | **PostgreSQL** | ❌ Belum diuji | Semua tes backend menggunakan SQLite in-memory. Migrasi Alembic hanya diuji di SQLite. |
| 7 | **Usability 3 pengguna** | ❌ Belum dilaksanakan | Template tersedia di `docs/USABILITY_TEST_TEMPLATE.md`. Eksekusi menunggu relawan. |
| 8 | **Audit aksesibilitas otomatis** | ❌ Belum dilakukan | Audit axe/Lighthouse belum dijalankan. |
| 9 | **Uji lintas browser** | ❌ Belum dilakukan | E2E hanya diuji di Chromium. Firefox dan Safari belum. |
| 10 | **Uji beban & penetrasi keamanan** | ❌ Belum dilakukan | Tidak ada uji beban atau security penetration testing. |
| 11 | **Dataset & model nyata** | ❌ Menunggu kelompok | Kategori sudah final (`provisional: false`), tetapi dataset kuliner nyata belum ada. Pelatihan CNN/SVM menunggu data berizin dan test set minimal ≥10 sampel per kelas. |
| 12 | **Reproduce tes di lingkungan baru** | ❌ Belum dilakukan | Angka-angka di laporan ini belum direproduksi ulang di Antigravity. Node.js & Python tidak tersedia di sandbox. |

---

## 7. Hal yang Terblokir (Menunggu Keputusan/Akses Kelompok)

| Item | Dibutuhkan untuk |
|---|---|
| Dataset kuliner ≥30 sampel uji per kelas, berlabel, berlisensi | Pelatihan & evaluasi CNN/SVM |
| Bobot pralatih (pretrained weights) untuk eksperimen frozen | Eksperimen frozen vs fine-tune yang bermakna |
| API key LLM (Anthropic / OpenAI-compatible) | Menjalankan 10 skenario LLM ke layanan nyata |
| Layanan pinning IPFS (Kubo lokal atau Pinata JWT) | Uji IPFS end-to-end nyata |
| RPC Sepolia + akun deployer + ETH testnet | Deployment kontrak ke Sepolia |
| 3 relawan usability (mahasiswa/masyarakat umum) | Eksekusi usability test |

---

*Diperbarui: 2026-11-20 (sesi Antigravity — tulis ulang dari data handover Claude 2026-11-20)*
