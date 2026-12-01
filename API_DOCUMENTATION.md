# API_DOCUMENTATION

Basis: `/api`. Dokumentasi interaktif otomatis: `GET /docs` (OpenAPI) pada backend. Otentikasi: `Authorization: Bearer <JWT>` (masa berlaku 480 menit; peran dibaca dari database pada setiap permintaan, bukan dari klaim token). Error: `{"detail": "teks"}` atau `{"detail": {"code": "...", "message": "...", "errors": [...]}}`.

| Metode & jalur | Akses | Fungsi |
|---|---|---|
| `POST /auth/register` | publik | daftar sebagai `creator`/`visitor` |
| `POST /auth/login` · `POST /auth/logout` · `GET /auth/me` | publik / login | sesi |
| `POST /auth/wallet/challenge` · `POST /auth/wallet/verify` | kreator, kurator | buktikan alamat wallet lewat tanda tangan EIP-191 (nonce sekali pakai) |
| `GET /categories` · `GET /licenses` | publik | daftar pilihan (tiga kategori final; lihat penanda `provisional`) |
| `GET /gallery` (`q`, `category`, `page`, `page_size`) | publik | galeri: hanya `approved/publishing/published` |
| `GET /gallery/{work_id}` | publik* | detail; draf/gagal hanya untuk pemilik/kurator |
| `GET /images/{id}` | sesuai visibilitas karya | berkas foto |
| `GET /verify/{work_id}?check_ipfs=` | publik | bukti blockchain: baca langsung kontrak (pemilik saat ini), cek integritas IPFS bila diminta |
| `GET /chain/config` · `GET /system/status` · `GET /health` | publik | konfigurasi jaringan, status AI/LLM/IPFS/RPC |
| `POST /dishes` · `PUT /dishes/{id}` | kreator | buat/ubah draf (hanya `draft`/`revision`) |
| `GET /me/dishes` · `GET /me/dishes/{id}` | kreator (detail: juga kurator) | riwayat pengajuan |
| `POST/DELETE /dishes/{id}/images` | kreator | unggah/hapus foto (validasi & sanitasi) |
| `POST /dishes/{id}/classify` | kreator/kurator | CNN+SVM via AI Service; 503 `ai_unavailable` bila model tidak ada |
| `POST /dishes/{id}/category` | kreator (draf) / kurator (ditinjau) | koreksi kategori, tercatat |
| `POST /dishes/{id}/story/generate` · `/story/accept` | kreator/kurator | draf LLM berversi; 503 `llm_not_configured`, 422 `insufficient_facts`; hasil `refused` tidak dapat diterima |
| `POST /dishes/{id}/submit` | kreator | ajukan ke kurator (422 daftar kekurangan) |
| `GET /curation/queue` · `GET /curation/dishes/{id}` | kurator | antrean & detail penuh |
| `POST /curation/dishes/{id}/start-review · approve · request-revision · reject` | kurator | keputusan kurasi (catatan wajib untuk revisi/tolak) |
| `POST /curation/dishes/{id}/publish/prepare` | kurator | pin foto+metadata ke IPFS, status `publishing`, kembalikan parameter `mint` |
| `POST .../publish/abort` | kurator | wallet menolak/terputus/jaringan salah sebelum tx -> `approved` |
| `POST .../publish/submit-tx {tx_hash}` | kurator | verifikasi receipt+event dari RPC -> `published` / `failed` / tetap `publishing` |
| `GET .../publish/status` | kurator | periksa status dan verifikasi ulang tx pending; respons menyertakan status tx, hash, chain ID, dan detail error |
| `POST .../publish/recover-not-found` | kurator | pulihkan tx pending hanya pada Hardhat lokal jika hash tidak ada dan ID karya belum terbit on-chain |
| `POST .../publish/retry` | kurator | `failed` -> `approved` |

Kode status penting: 401 belum login, 403 peran salah, 404 tidak ada/tidak boleh dilihat, 409 transisi status tidak sah, 422 validasi, 502 LLM gagal, 503 layanan (AI/LLM/IPFS/RPC) tidak tersedia.
