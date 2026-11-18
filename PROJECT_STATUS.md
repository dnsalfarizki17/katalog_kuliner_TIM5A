# PROJECT_STATUS

_Diperbarui: 2026-11-19 (sesi 1 lanjutan)._ Dokumen ini dibuat dari pemeriksaan sebenarnya; klaim "selesai" hanya untuk yang sudah dijalankan.

## Hasil audit workspace
- Workspace awal **kosong**: tidak ada dataset, notebook, checkpoint, kontrak, ABI, atau dokumentasi praktikum. Hanya proposal (.docx) dan master prompt.
- Lingkungan: Python 3.13, Node 22, npm 10; tidak ada server PostgreSQL, tidak ada Docker daemon, 2 CPU / 7 GB RAM, tanpa GPU.
- Jaringan: PyPI dan npm dapat diakses; `pytorch.org`, `huggingface.co`, `binaries.soliditylang.org`, dan situs lain diblokir. Konsekuensi: bobot pralatih tidak dapat diunduh, tidak ada dataset foto yang dapat diambil, tidak ada akses RPC Sepolia dari workspace ini.

## Status per komponen

| Komponen | Status | Bukti |
|---|---|---|
| Smart Contract ERC-721 (`blockchain/contracts/KatalogKuliner.sol`) | **Selesai & teruji (lokal)** | 20 tes lulus; coverage 100% stmts/branch/func/lines (`npx hardhat coverage`). Gas lokal: mint ≈ 266k, transfer ≈ 55k. |
| Deploy script + konfigurasi Sepolia | Kode siap, **belum dijalankan** | Sepolia belum di-deploy (butuh persetujuan + akun latihan). |
| Backend: config, DB models, security, image sanitizer, AI client | Ditulis, **belum dijalankan/diuji** | — |
| Backend: router, IPFS, LLM, verifikasi chain, migrasi, seed | **Belum ada** | — |
| AI (dataset, preprocessing, CNN, SVM, evaluasi, service) | **Belum ada**; PyTorch sedang dipasang | — |
| Frontend | **Belum ada** | — |
| Dokumentasi teknis | Sebagian (DECISIONS, ARCHITECTURE, STATUS, TASKS) | — |

## Yang TIDAK ada (jangan dianggap selesai)
- Tidak ada dataset, tidak ada model terlatih, **tidak ada hasil evaluasi AI**.
- Tidak ada deployment Sepolia, tidak ada transaksi nyata di testnet.
- Tidak ada hasil uji usability.
- LLM belum terhubung ke API key.
