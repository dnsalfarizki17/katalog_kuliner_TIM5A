# PROJECT_HANDOVER — Katalog Pengetahuan Kuliner Lokal Terpadu (P7, Kelompok 7)

_Dibuat: 2026-11-20, untuk memindahkan proyek ke akun Claude lain. Semua isi dibedakan menjadi **[TERVERIFIKASI]** (dijalankan ulang pada sesi ini tepat sebelum pembuatan arsip) dan **[CATATAN]** (berasal dari percakapan/dokumen, tidak dijalankan ulang)._

## 1. Identitas dan tujuan
- Kelompok 7, Politeknik Negeri Samarinda. Tema P7: **AI + Blockchain**. Spesifikasi utama: `Proposal_Kelompok_7_Katalog_Pengetahuan_Kuliner_Revisi_Format.docx` (berkas proposal itu sendiri **tidak ada di arsip ini**; lihat bagian 12).
- Tujuan: katalog pengetahuan kuliner lokal. Kreator mengunggah foto + fakta → klasifikasi CNN (pembanding SVM) → draf narasi LLM dari fakta katalog (opsional) → tinjauan kurator → pin IPFS → kurator menandatangani mint ERC-721 lewat wallet → galeri hanya menampilkan karya setelah transaksi **terkonfirmasi** di chain → pengunjung memverifikasi.
- Aturan tetap: tidak meminta/menyimpan seed phrase atau private key; API key hanya lewat environment; tidak ada hasil AI/transaksi/dataset palsu; backend dan AI tidak pernah menandatangani transaksi wallet pengguna; status "Published" hanya setelah transaksi terkonfirmasi; tidak ada deployment/transaksi jaringan publik tanpa persetujuan eksplisit pengguna.

## 2. Teknologi
Solidity 0.8.28 + OpenZeppelin v5 + Hardhat 2 (solc-js, lokal chainId 31337; konfigurasi Sepolia 11155111) · FastAPI + SQLAlchemy 2 + Alembic + PyJWT + bcrypt + web3.py (baca saja) + eth-account · PyTorch (CPU) CNN, scikit-learn SVM (histogram HSV + GLCM), OpenCV, scikit-image · LLM abstraksi (`anthropic` | `openai_compatible` | `none`) · IPFS provider `local` (DEV) | `kubo` | `pinata` · React 18 + Vite 5 + react-router + ethers v6 · Playwright untuk E2E.

## 3. Struktur direktori (111 file terlacak git; daftar lengkap di Lampiran A)
```
katalog-kuliner/
  README.md  PROJECT_HANDOVER.md  PROJECT_STATUS.md  PROJECT_TASKS.md  PROJECT_DECISIONS.md  ARCHITECTURE.md
  DATABASE_SCHEMA.md  API_DOCUMENTATION.md  AI_DOCUMENTATION.md  BLOCKCHAIN_DOCUMENTATION.md  IPFS_DOCUMENTATION.md  TESTING_REPORT.md
  .env.example  .gitignore
  config/        categories.json (SEMENTARA, 3 kategori provisional)  licenses.json
  blockchain/    contracts/KatalogKuliner.sol  test/*.test.js  scripts/{deploy,preflight-sepolia,record-tx}.js + scripts/lib/  hardhat.config.js  abi/  package(-lock).json
  backend/       app/{routers,services,models,...}  alembic/  tests/  requirements.txt
  AI/            common.py cnn.py features.py  scripts/  service/app.py  evaluation/llm_scenarios.json  dataset/{MANIFEST_SPEC.md,manifest.template.csv}  tests/  requirements.txt
  frontend/      src/{pages,api.js,wallet.js,auth.jsx,...}  package(-lock).json  vite.config.js
  e2e/           run_e2e.py
  docs/          USABILITY_TEST_TEMPLATE.md
```

## 4. Fitur yang sudah diimplementasikan (kode ada dan lulus tes lokal)
- **Kontrak**: `mint(creator, workId, uri)` hanya `CURATOR_ROLE`; workId unik; tanpa setter URI; event `WorkMinted`; `getWork`, `tokenIdOfWork`, `isWorkIssued`.
- **Backend (38 endpoint)**: auth + role, tautan wallet (tanda tangan EIP-191, nonce sekali pakai), unggah foto tersanitasi (EXIF dibuang), CRUD hidangan/fakta/sumber, klasifikasi via AI service, narasi LLM berversi, kurasi/review, alur publikasi (`prepare` → wallet mint → `submit-tx` verifikasi receipt+event dari RPC → published/failed; `abort`; `retry`), endpoint publik galeri + `/verify` (kini memeriksa metadata **dan foto** + status pin), seed `[DEMO]`.
- **AI**: audit dataset, split berbasis grup (duplikat persis + hampir-sama, grup lintas kelas), CNN (scratch/frozen/finetune), SVM, evaluasi (accuracy/precision/recall/macro-F1/confusion matrix/waktu/contoh salah), eksperimen terkontrol frozen vs fine-tuned, AI service (503 bila tanpa model).
- **LLM**: guardrail (min 2 fakta, filter topik terlarang, fakta sebagai data, penanda penolakan), draf wajib "Terima" manusia, 10 skenario uji + runner (`--dry-run` berlabel).
- **Frontend**: landing, galeri, detail, verifikasi blockchain, auth, dashboard kreator & kurator, editor, review, panel wallet.
- **Perangkat fase ini (baru)**: template manifest + spesifikasi, `init_dataset.py`, `audit_dataset.py` (lisensi, path, label vs folder, hampir-duplikat lintas label, keragaman latar, `--manifest-only`), `dataset_report.py`, `--norm imagenet` pada training, `preflight-sepolia.js`, `record-tx.js`.

## 5. Status pengujian terakhir — [TERVERIFIKASI] 2026-11-20, dijalankan ulang di lingkungan ini
| Suite | Hasil | Konteks |
|---|---|---|
| Kontrak (`npx hardhat test`) | **28/28** | 20 tes kontrak (12 kategori proposal bernomor 1–12) + 8 tes alat (record-tx, preflight). Jaringan Hardhat **lokal** |
| Coverage kontrak | **100%** stmt/branch/func/line | `KatalogKuliner.sol`, lokal |
| Backend (`pytest`) | **56/56** | lihat bagian 6 |
| AI (`pytest`) | **20/20** | lihat bagian 6 |
| Frontend `npm run build` | sukses | — |
| Browser E2E (`e2e/run_e2e.py`) | **49/49** | stack lokal nyata, wallet = shim EIP-1193 ke akun Hardhat |
Gas lokal: mint 266.181, transfer 55.121 (Hardhat; **bukan** Sepolia).

## 6. AI 18/18 → kini 20/20, backend 56/56 — konteks (penting agar tidak salah dibaca)
- Angka "AI 18/18" dari percakapan adalah titik tengah; setelah itu ditambah 2 tes (eksperimen frozen/fine-tuned dan penolakan `--norm imagenet`) → **20/20 terverifikasi**. Backend: 24 (fase sebelumnya) + 32 tes baru = **56/56**.
- **AI 20 tes memakai data SINTETIS berlabel SMOKE** (bentuk geometri acak), bukan foto kuliner. Hasilnya hanya membuktikan **kode berjalan** (split tanpa kebocoran, training, checkpoint, inferensi, evaluasi, perangkat dataset). **Tidak ada akurasi/F1 nyata. Tidak ada model terlatih. Jangan dilaporkan sebagai hasil penelitian.**
- Tes frozen/fine-tuned memakai berkas bobot **inisialisasi acak (RANDOM-INIT-TEST-ONLY)**, bukan bobot pralatih; yang dibuktikan hanya bahwa backbone frozen identik dengan berkas dan fine-tune mengubahnya.
- **Backend 56 tes** mencakup: alur API/role/validasi; alur chain nyata ke node Hardhat lokal (6 skenario integrasi, termasuk skenario 6 kini juga untuk **foto**); adapter IPFS Kubo/Pinata dan adapter LLM Anthropic/OpenAI-compatible **terhadap server HTTP TIRUAN lokal** (`backend/tests/fakes.py`). Tiruan ≠ layanan nyata: bentuk permintaan sesuai asumsi dari dokumentasi API, belum divalidasi ke Kubo/Pinata/Anthropic sungguhan.

## 7. Kondisi frontend — [TERVERIFIKASI]
Build sukses; E2E 49/49 (termasuk wallet menolak transaksi, jaringan salah, wallet terputus, tampilan mobile tanpa scroll horizontal, tanpa error konsol). Halaman Verify terbaru (status metadata + foto + pin) sudah ikut diuji E2E. **Belum**: MetaMask asli, audit aksesibilitas otomatis (axe/Lighthouse), uji usability. JWT disimpan di localStorage (risiko XSS dicatat).

## 8. Kondisi IPFS dan LLM
- **IPFS** — Terverifikasi: provider `local` (CIDv1 raw sha2-256 dicek terhadap vektor publik berkas kosong), validasi bentuk CID, penolakan CID berbahaya, pin status, kegagalan layanan (500/401/JSON rusak/timeout/CID salah/layanan mati), kredensial hanya di header Authorization ke URL terkonfigurasi, tanpa konfigurasi = nol permintaan keluar. **Belum**: Kubo/Pinata nyata. `local` bukan pinning publik (DEV) dan sistem melaporkannya jujur.
- **LLM** — Terverifikasi: konfigurasi lewat env, penolakan tanpa konfigurasi (nol permintaan keluar), bentuk permintaan/penguraian respons kedua adapter (tiruan), galat tidak membocorkan kunci, struktur 10 skenario (2 multi-turn, 2 di luar konteks, fakta, relevansi, penolakan), runner `--dry-run` berlabel dan menolak jalan tanpa provider. **Belum**: satu pun panggilan ke LLM nyata → **tidak ada hasil 10 skenario nyata**; filter topik terlarang = heuristik kata kunci.

## 9. Posisi terakhir audit Sepolia
- Selesai (kode + tes lokal): `hardhat.config.js` jaringan `sepolia` (aktif bila `SEPOLIA_RPC_URL` diisi; chainId 11155111; kunci dari env), `deploy.js` (menolak jaringan publik tanpa `CONFIRM_REAL_NETWORK_DEPLOY=yes`; menulis alamat/ABI/gasUsed; mencetak variabel `.env` berikutnya + tautan Etherscan), `preflight-sepolia.js` (offline default; online hanya baca), `record-tx.js` (bukti deploy/mint/transfer dari receipt, gasUsed), backend memverifikasi chainId+receipt+event, tautan explorer, `gas_used` tercatat.
- Preflight pada konfigurasi workspace ini: **GAGAL yang diharapkan** — `SEPOLIA_RPC_URL` dan `DEPLOYER_PRIVATE_KEY` belum diisi; kontrak 7.214 byte (< batas 24.576).
- **TIDAK dilakukan**: deployment, transaksi, atau panggilan RPC ke jaringan publik. Tidak ada alamat/tx hash Sepolia. Menunggu persetujuan eksplisit pengguna + akun latihan + RPC.
- Temuan kecil belum dibenahi: `npx hardhat run scripts/deploy.js --network sepolia` tanpa `SEPOLIA_RPC_URL` menampilkan galat Hardhat generik (jaringan tidak terdefinisi) alih-alih pesan ramah; jalankan `preflight-sepolia.js` lebih dulu.

## 10. Pekerjaan yang belum selesai
**Dikerjakan pada fase terakhir tetapi dokumennya BELUM ditulis** (kode sudah ada, dokumen tertinggal):
1. **Traceability matrix** persyaratan proposal → tes (permintaan Tugas 7). Bahan: 12 tes kontrak bernomor 1–12; 6 skenario integrasi di `backend/tests/test_chain_e2e.py`; 10 skenario LLM di `AI/evaluation/llm_scenarios.json`; usability masih template.
2. **Dokumen yang masih STALE** (menyebut angka lama 20/24/11 atau perilaku lama): `TESTING_REPORT.md`, `IPFS_DOCUMENTATION.md` (verifikasi kini juga foto + pin), `AI_DOCUMENTATION.md` (opsi `--norm`, perangkat dataset, perbaikan split lintas-kelas, margin dHash), `BLOCKCHAIN_DOCUMENTATION.md` (preflight/record-tx), `PROJECT_STATUS.md`, `PROJECT_TASKS.md`, `PROJECT_DECISIONS.md`.
3. Laporan kesiapan CNN/SVM, LLM, IPFS, Sepolia, dan tabel "kebutuhan kelompok" sebagai dokumen tersendiri (isi substansinya ada di bagian 5–9 dan 12 berkas ini).

**Terblokir keputusan/data kelompok**: tiga kategori final (`config/categories.json` masih provisional) · dataset foto berizin + `manifest.csv` + `group_id` (spesifikasi di `AI/dataset/MANIFEST_SPEC.md`) · bobot pralatih (atau latih di mesin berinternet) · penyedia LLM + API key · layanan pinning IPFS (Kubo/Pinata) · RPC Sepolia + akun latihan + **persetujuan eksplisit** deploy · 3 relawan usability.

**Pekerjaan teknis lain**: uji PostgreSQL (hanya SQLite teruji), uji MetaMask asli, audit aksesibilitas, pertimbangan cookie httpOnly untuk JWT, perluas guard topik terlarang.

## 11. Instruksi melanjutkan di akun baru
```bash
unzip PROJECT_SOURCE_CODE.zip && cd katalog-kuliner
cp .env.example .env            # isi nilai; JANGAN commit .env; jangan pernah isi seed phrase
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt -r AI/requirements.txt   # torch CPU: pip install torch (butuh jaringan)
(cd blockchain && npm ci)  ;  (cd frontend && npm ci)
# verifikasi (urutan yang dipakai pada sesi ini)
(cd blockchain && npx hardhat test && npx hardhat coverage)      # 28 lulus, coverage 100%
(cd backend && python -m pytest -q)                              # 56 lulus
(cd AI && python -m pytest -q)                                   # 20 lulus (~2,5 menit)
(cd frontend && npm run build)
pip install playwright && playwright install chromium            # bila belum ada
(cd e2e && ../.venv/bin/python run_e2e.py)                       # 49/49
```
Catatan lingkungan asal: tanpa akses ke pytorch.org/huggingface.co/binaries.soliditylang.org, sehingga kompilasi memakai solc-js (`USE_NATIVE_SOLC=1` untuk unduhan standar Hardhat). Di lingkungan berinternet normal, `pip install torch` dan unduhan compiler biasa dapat dipakai.

Urutan kerja berikutnya (setelah keputusan kelompok): (a) tulis traceability matrix + perbarui dokumen stale; (b) `python AI/scripts/init_dataset.py` → isi manifest → `audit_dataset.py` → `make_splits.py` → `train_cnn.py`/`train_svm.py` → `evaluate.py` (test sekali) → `run_experiment.py` → `dataset_report.py`; (c) set env LLM → `run_llm_scenarios.py` (tanpa `--dry-run`); (d) dengan persetujuan eksplisit: `preflight-sepolia.js` → deploy → `record-tx.js` untuk mint & transfer; (e) uji usability dengan `docs/USABILITY_TEST_TEMPLATE.md`.
Prompt lanjutan yang dipakai pengguna (aturan "jangan membuat data palsu") tetap berlaku; baca `PROJECT_DECISIONS.md` sebelum mengubah arsitektur.

## 12. Yang TIDAK ada di arsip (tidak dipulihkan / memang belum ada)
| Item | Status |
|---|---|
| `Proposal_Kelompok_7_...docx` dan lampiran master prompt | Berkas milik pengguna; tidak dikemas (tidak dibuat oleh proyek). Pengguna perlu melampirkan lagi di akun baru. Teks proposal hanya tersimpan di scratchpad sesi (tidak ikut) |
| Dataset foto, `manifest.csv` berisi data, `splits.csv` | **Belum pernah ada** (tidak ada yang hilang). Hanya template/spesifikasi yang dikemas |
| Model CNN/SVM terlatih, hasil evaluasi AI | **Belum pernah ada** |
| Hasil run LLM nyata | **Belum pernah ada** |
| `blockchain/deployments/localhost-31337.json`, `artifacts/`, `cache/`, `coverage/` | Artefak buatan ulang (`npx hardhat compile/test`); sengaja tidak dikemas. `blockchain/abi/KatalogKuliner.json` **dikemas** |
| `e2e/screenshots/`, `e2e/last_result.json` | Keluaran E2E, dibuat ulang saat E2E dijalankan |
| `node_modules`, `.venv`, cache, `.env` | Sengaja dikecualikan; tidak ada `.env` berisi rahasia di proyek |
| Riwayat git | Dikemas terpisah sebagai bagian arsip (`.git` disertakan) agar 7 commit + perubahan terakhir tetap ada |

Tidak ada file kode yang gagal dipulihkan: seluruh isi workspace masih tersedia dan diperiksa langsung dari disk, bukan dari percakapan.

## Lampiran A — Daftar file yang disertakan dalam arsip (git ls-files, 111 berkas)

```
.env.example
.gitignore
AI/cnn.py
AI/common.py
AI/dataset/MANIFEST_SPEC.md
AI/dataset/manifest.template.csv
AI/evaluation/llm_scenarios.json
AI/features.py
AI/requirements.txt
AI/scripts/audit_dataset.py
AI/scripts/dataset_report.py
AI/scripts/evaluate.py
AI/scripts/init_dataset.py
AI/scripts/make_splits.py
AI/scripts/run_experiment.py
AI/scripts/run_llm_scenarios.py
AI/scripts/train_cnn.py
AI/scripts/train_svm.py
AI/service/__init__.py
AI/service/app.py
AI/tests/__init__.py
AI/tests/synthetic.py
AI/tests/test_dataset_tools.py
AI/tests/test_pipeline.py
AI_DOCUMENTATION.md
API_DOCUMENTATION.md
ARCHITECTURE.md
BLOCKCHAIN_DOCUMENTATION.md
DATABASE_SCHEMA.md
IPFS_DOCUMENTATION.md
PROJECT_DECISIONS.md
PROJECT_HANDOVER.md
PROJECT_STATUS.md
PROJECT_TASKS.md
README.md
TESTING_REPORT.md
backend/alembic.ini
backend/alembic/env.py
backend/alembic/script.py.mako
backend/alembic/versions/0001_skema_awal.py
backend/app/__init__.py
backend/app/bootstrap.py
backend/app/cli.py
backend/app/config.py
backend/app/db.py
backend/app/main.py
backend/app/models.py
backend/app/routers/__init__.py
backend/app/routers/auth.py
backend/app/routers/curation.py
backend/app/routers/dishes.py
backend/app/routers/public.py
backend/app/routers/publish.py
backend/app/schemas.py
backend/app/security.py
backend/app/seed_demo.py
backend/app/serializers.py
backend/app/services/__init__.py
backend/app/services/ai_client.py
backend/app/services/chain.py
backend/app/services/images.py
backend/app/services/ipfs.py
backend/app/services/llm.py
backend/app/services/metadata.py
backend/requirements.txt
backend/tests/__init__.py
backend/tests/conftest.py
backend/tests/fakes.py
backend/tests/helpers.py
backend/tests/test_api_flow.py
backend/tests/test_chain_e2e.py
backend/tests/test_ipfs_providers.py
backend/tests/test_llm.py
backend/tests/test_llm_providers.py
blockchain/abi/KatalogKuliner.json
blockchain/contracts/KatalogKuliner.sol
blockchain/hardhat.config.js
blockchain/package-lock.json
blockchain/package.json
blockchain/scripts/deploy.js
blockchain/scripts/lib/preflight.js
blockchain/scripts/lib/record-tx.js
blockchain/scripts/preflight-sepolia.js
blockchain/scripts/record-tx.js
blockchain/test/EvidenceTools.test.js
blockchain/test/KatalogKuliner.test.js
config/categories.json
config/licenses.json
docs/USABILITY_TEST_TEMPLATE.md
e2e/run_e2e.py
frontend/index.html
frontend/package-lock.json
frontend/package.json
frontend/src/App.jsx
frontend/src/WalletPanel.jsx
frontend/src/api.js
frontend/src/auth.jsx
frontend/src/components.jsx
frontend/src/main.jsx
frontend/src/pages/Auth.jsx
frontend/src/pages/CreatorDashboard.jsx
frontend/src/pages/CuratorDashboard.jsx
frontend/src/pages/CuratorReview.jsx
frontend/src/pages/DishDetail.jsx
frontend/src/pages/DishEditor.jsx
frontend/src/pages/Gallery.jsx
frontend/src/pages/Landing.jsx
frontend/src/pages/Verify.jsx
frontend/src/styles.css
frontend/src/wallet.js
frontend/vite.config.js
```

Berkas tambahan di arsip: folder `.git` (riwayat commit). Tidak disertakan: lihat bagian 12.
