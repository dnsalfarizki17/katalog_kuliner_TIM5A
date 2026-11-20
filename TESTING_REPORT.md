# TESTING_REPORT

Dijalankan pada 2026-11-19, lingkungan: Linux 2 CPU / 7 GB, tanpa GPU, Python 3.13, Node 22, PyTorch 2.15 (CPU), Hardhat lokal. Semua angka di bawah berasal dari eksekusi nyata.

## Ringkasan
| Suite | Perintah | Hasil |
|---|---|---|
| Smart Contract | `cd blockchain && npx hardhat test` | **20/20 lulus** |
| Coverage kontrak | `npx hardhat coverage` | **100% statements / branches / functions / lines** |
| Backend (API + chain nyata lokal) | `cd backend && ../.venv/bin/python -m pytest tests` | **24/24 lulus** (termasuk 10 tes integrasi dengan node Hardhat nyata) |
| Pipeline AI (data sintetis SMOKE) | `.venv/bin/python -m pytest AI/tests` | **11/11 lulus** |
| E2E browser (Playwright, stack nyata) | `cd e2e && ../.venv/bin/python run_e2e.py` | **49/49 pemeriksaan lulus** |
| Migrasi | `alembic upgrade head / downgrade base / upgrade head` (SQLite) | berhasil |

## 12 tes Smart Contract wajib proposal
Mint sah, mint tanpa peran, penerima tidak valid, parameter tidak valid, ID karya duplikat, pembacaan metadata, pemilik setelah mint, transfer sah, transfer tanpa hak, transfer ke alamat nol, event benar, revert tidak mengubah state — semuanya ada pada `blockchain/test/KatalogKuliner.test.js` (bernomor 1–12) ditambah 8 tes pendukung.
Functions/branches: 100% / 100%. Pengecualian: kode OpenZeppelin. Gap: tidak ada baris tak tercakup. Gas lokal: mint ≈ 266.181, transfer ≈ 55.121.

## 6 skenario integrasi
| # | Skenario | Bukti |
|---|---|---|
| 1 | Alur sukses | `test_scenario1_success_full_flow_then_verify_and_transfer` (kontrak nyata di node lokal: pin IPFS lokal, mint ditandatangani akun kurator, verifikasi event, transfer, pemilik berubah) dan E2E bagian B–D lewat browser (tanda tangan lewat shim wallet ke akun terbuka node Hardhat) |
| 2 | Berkas rusak | `test_upload_validation_corrupt_nonimage_and_exif_stripped` (terpotong, bukan gambar, kosong, skrip, terlalu besar, EXIF dibuang); E2E "Berkas rusak ditolak" |
| 3 | Layanan/model AI gagal | `test_ai_unavailable_is_handled...`, `test_ai_http_client_handles_down_service`, `test_service_503_without_models...`; E2E menjalankan AI service sungguhan **tanpa checkpoint** -> pesan jelas, tanpa prediksi palsu |
| 4 | Prediksi dikoreksi | `test_ai_unavailable_is_handled_and_prediction_correction_logged` — **memakai prediksi MOCK** (berlabel `service_mode=mock`) karena belum ada model terlatih; hanya menguji logika koreksi & pencatatan, bukan akurasi |
| 5 | Transaksi ditolak / jaringan salah | `test_scenario5...`, `test_reverted_tx_is_failed_never_published`, `test_wrong_network_rpc_detected`, `test_tx_for_other_work_is_rejected_as_mismatch`; E2E: tolak di wallet, chainId salah, wallet terputus -> kembali `Disetujui`, tanpa bukti blockchain |
| 6 | Media IPFS hilang/berubah | `test_scenario6_ipfs_media_changed_or_missing_detected` (penyedia `local`): `changed` dan `unreachable` terdeteksi; bukti on-chain tetap terbaca terpisah |

Tambahan: kreator tidak dapat memakai API kurator (403, juga diuji lewat HTTP langsung pada E2E), kurator tidak dapat mendaftar sendiri, replay tanda tangan wallet ditolak, tx hash tidak dapat dipakai ulang, RPC mati -> 503 dan status tidak berubah, IPFS mati -> 503 dan karya tetap `approved`.

## Pengujian UI
E2E memeriksa: filter kategori, pencarian, pesan kosong, rantai bukti tidak menyatakan terbit sebelum terkonfirmasi, semua bidang halaman verifikasi (Token ID, pemilik, kreator, kontrak, CID, token URI, chain ID, status, tx hash, gasUsed), tanpa scroll horizontal pada 390 px, tanpa error JavaScript pada konsol. Tinjauan visual dilakukan dari tangkapan layar (landing, detail, verifikasi, mobile). **Belum dilakukan:** audit aksesibilitas otomatis (axe/Lighthouse) dan uji lintas browser selain Chromium.

## Belum dilakukan / keterbatasan (tidak boleh dianggap lulus)
- **Evaluasi AI nyata (CNN, SVM, frozen vs fine-tuned): belum ada** — tidak ada dataset. Tes AI hanya memverifikasi kode memakai data sintetis.
- **LLM nyata & 10 skenario:** belum dijalankan (tanpa API key). Hanya guardrail yang diuji dengan penyedia palsu.
- **Sepolia:** belum ada deployment/transaksi; gas Sepolia belum diukur. Semua bukti transaksi di atas dari **Hardhat lokal**.
- **MetaMask sungguhan:** belum diuji; E2E memakai shim EIP-1193. Perubahan akun/jaringan dalam MetaMask asli perlu diuji manual.
- **PostgreSQL:** belum diuji (hanya SQLite). **IPFS Kubo/Pinata:** belum diuji terhadap layanan sungguhan.
- **Usability 3 pengguna:** belum dilaksanakan; templat di `docs/USABILITY_TEST_TEMPLATE.md`.
- Tidak ada uji beban/keamanan penetrasi.
