# ARCHITECTURE

## Komponen

```mermaid
flowchart LR
  subgraph Browser
    FE[Frontend React + Vite<br/>ethers.js]
    MM[MetaMask / wallet]
  end
  subgraph Server
    BE[Backend FastAPI<br/>auth, REST, DB, IPFS, verifikasi tx]
    AI[AI Service FastAPI<br/>preprocessing, CNN, SVM]
    DB[(SQLite dev / PostgreSQL)]
  end
  LLM[[Penyedia LLM<br/>dikonfigurasi via env]]
  IPFS[(IPFS: local / Kubo / Pinata)]
  CH[(Chain: Hardhat lokal / Sepolia<br/>KatalogKuliner ERC-721)]

  FE -- REST + JWT --> BE
  BE -- HTTP /classify --> AI
  BE -- prompt + fakta katalog --> LLM
  BE -- upload foto & metadata --> IPFS
  BE -- RPC read-only: receipt, ownerOf --> CH
  FE -- minta tanda tangan --> MM
  MM -- mint(creator, workId, ipfs://CID) --> CH
  BE --- DB
```

Batas tanggung jawab: **backend dan AI tidak pernah memegang private key**. Transaksi `mint` ditandatangani wallet kurator di browser (MetaMask). Backend hanya menyiapkan CID/URI dan kemudian memverifikasi hasilnya dari RPC.

## Alur publikasi (status karya)

```
draft -> submitted -> reviewing -> approved -> publishing -> published
              \-> revision (-> draft/submitted)   \-> (tx ditolak) approved
              \-> rejected                          \-> (tx revert) failed -> approved (coba lagi)
```

1. Kreator membuat karya (`draft`), mengunggah foto, mengisi fakta/sumber/lisensi, menjalankan klasifikasi AI (opsional koreksi), meminta draf narasi LLM (opsional), lalu `submit`.
2. Kurator `reviewing` -> `approve` / `request_revision` / `reject`; dapat mengoreksi kategori.
3. `POST /dishes/{id}/publish/prepare` (kurator): foto + metadata JSON final diunggah ke IPFS -> `tokenURI = ipfs://<CID metadata>`; status `publishing`; respons berisi parameter `mint(creator, workId, tokenURI)`.
4. Frontend meminta MetaMask mengirim transaksi. Penolakan pengguna -> `POST .../publish/abort` -> kembali `approved` (tidak ada transaksi).
5. `POST .../publish/submit-tx {tx_hash}` -> backend membaca receipt dari RPC; `status==1` + event `WorkMinted` cocok (kontrak, workId, kreator, tokenURI) -> membuat `blockchain_assets`, status `published`. Revert/jaringan salah -> `failed`. Receipt belum ada -> tetap `publishing`.

## Kontrak komunikasi

- Kategori/kelas AI: satu sumber `config/categories.json` (slug = label kelas).
- ID karya `FOOD-###` = kunci penghubung data katalog, foto, hasil AI, catatan kurator, CID, token ID, dan transaksi.
- AI Service `POST /classify` (multipart `file`) -> `{cnn: {...}|null, svm: {...}|null, mode, ...}`; 503 + `detail` bila model belum ada.
- Metadata IPFS: lihat `IPFS_DOCUMENTATION.md`.

## Peta kode (kondisi terverifikasi 2026-11-20)

| Lapisan | Lokasi | Catatan |
|---|---|---|
| Kontrak | `blockchain/contracts/KatalogKuliner.sol` | `mint(creator, workId, uri)` hanya `CURATOR_ROLE`; `workId` unik; tanpa setter URI |
| Backend | `backend/app/{routers,services}` | 38 endpoint; services: `images`, `ai_client`, `ipfs`, `metadata`, `chain`, `llm` |
| DB | `backend/app/models.py`, `backend/alembic/` | 13 tabel; lihat `DATABASE_SCHEMA.md` |
| AI | `AI/{common,cnn,features}.py`, `AI/scripts/`, `AI/service/app.py` | CNN utama, SVM pembanding; service 503 tanpa model |
| Frontend | `frontend/src/{pages,api.js,wallet.js,auth.jsx}` | Wallet hanya via `window.ethereum` + ethers v6 |
| E2E | `e2e/run_e2e.py` | Stack nyata lokal; wallet shim ke akun Hardhat |

Konfigurasi: seluruh rahasia/endpoint melalui environment (`.env.example`); `.env` ter-ignore.
Perubahan dibanding rancangan awal: hanya penambahan status `rejected` dan jalur abort/retry (lihat `PROJECT_DECISIONS.md` T14); teknologi dan komponen tidak diganti.
