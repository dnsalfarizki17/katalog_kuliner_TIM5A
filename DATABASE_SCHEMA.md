# DATABASE_SCHEMA

ORM: SQLAlchemy 2. Migrasi: Alembic (`backend/alembic/versions/0001_skema_awal.py`). Teruji: `upgrade head` -> `downgrade base` -> `upgrade head` pada **SQLite**. **Belum diuji pada PostgreSQL** (server tidak tersedia di lingkungan pengembangan); kode tidak memakai fitur khusus SQLite, kolom JSON memakai tipe `JSON` portabel.

```mermaid
erDiagram
  users ||--o{ dishes : "mengajukan (creator_id)"
  users ||--o{ contributors : "user_id"
  categories ||--o{ dishes : "category_id"
  licenses ||--o{ dishes : "license_id"
  contributors ||--o{ dishes : "contributor_id"
  dishes ||--o{ dish_images : ""
  dishes ||--o{ sources : ""
  dishes ||--o{ dish_facts : ""
  sources ||--o{ dish_facts : "source_id"
  dishes ||--o{ ai_predictions : ""
  dish_images ||--o{ ai_predictions : "image_id"
  dishes ||--o{ ai_generated_stories : ""
  dishes ||--o{ reviews : ""
  users ||--o{ reviews : "reviewer_id"
  dishes ||--o| blockchain_assets : "1:1"
  dishes ||--o{ transactions : ""
```

## Tabel
| Tabel | Isi utama |
|---|---|
| `users` | email unik, `password_hash` (bcrypt), `role` (creator/curator/visitor), `wallet_address`, `wallet_verified_at`, `wallet_nonce` (sekali pakai) |
| `categories` | `slug` unik (label kelas AI), `name`, `is_provisional`; disinkronkan dari `config/categories.json` saat start |
| `licenses` | `code` unik, `name`, `url`; dari `config/licenses.json` |
| `contributors` | nama atribusi, peran, `public_consent` (nama hanya dipublikasikan bila true) |
| `dishes` | `work_id` unik (`FOOD-###`, kunci penghubung semua data), nama, kategori, asal daerah, cerita, `status`, kreator, kontributor, lisensi, catatan izin, `is_demo`, `metadata_cid`, `metadata_sha256`, `token_uri` |
| `sources` | rujukan sumber per karya (citation, url, jenis) |
| `dish_facts` | fakta (bahan/ciri-khas/asal-usul/penyajian/lainnya) + `source_id`; satu-satunya konteks LLM |
| `dish_images` | berkas tersimpan (tanpa EXIF), `sha256`, ukuran, `cid` IPFS |
| `ai_predictions` | per model (`cnn`/`svm`): label, confidence, probabilitas, waktu preprocessing/inferensi, `service_mode` (real/mock), koreksi manusia |
| `ai_generated_stories` | versi narasi LLM: instruksi, teks, status, penyedia, nama model, **system prompt, user prompt, konteks JSON**, parameter |
| `reviews` | jejak audit kurasi dan penerbitan (aksi, catatan, pelaku) |
| `blockchain_assets` | **hanya dibuat setelah tx terverifikasi on-chain**: chain, kontrak, token ID, URI, kreator, kurator, tx hash (unik), blok, gasUsed |
| `transactions` | siklus tx: `prepared` -> `pending` -> `confirmed` / `reverted` / `wrong_network` / `rejected` / `failed`, beserta receipt |

## Status karya
`draft -> submitted -> reviewing -> approved -> publishing -> published`; cabang: `revision`, `rejected` (final), `failed` (tx gagal; dapat dicoba ulang ke `approved`). Galeri publik hanya menampilkan `approved`, `publishing`, `published`; `published` mensyaratkan baris `blockchain_assets`.

## Aturan validasi
- Email format valid & unik; kata sandi 8–128 karakter; peran pendaftaran hanya `creator`/`visitor` (kurator dibuat lewat CLI admin).
- Dish: nama 2–200; fakta harus bertipe dari daftar tetap; `source_index` harus menunjuk sumber yang ada; URL sumber wajib http(s).
- Pengajuan (`submit`) menolak bila: tanpa foto, tanpa kategori, tanpa asal daerah, tanpa cerita, tanpa sumber/fakta, ada fakta tanpa sumber, tanpa lisensi, lisensi "IZIN-PEMILIK" tanpa catatan izin, tanpa kontributor, atau wallet kreator belum diverifikasi.
- Foto: didekode ulang oleh Pillow, format JPEG/PNG/WebP, maks 8 MB dan 40 juta piksel, minimal 32×32, duplikat (sha256) ditolak, metadata dibuang.
- Kendala DB: `work_id` unik, `(dish_id, version)` cerita unik, `mint_tx_hash` unik, `(chain_id, contract, token_id)` unik, foreign key aktif.

## Data DEMO
`python -m app.cli seed-demo` membuat 6 entri berlabel `[DEMO]`/`is_demo=true` dengan gambar placeholder generatif, status `approved` (bukan `published`), tanpa CID/token/transaksi. Ditolak pada `APP_ENV=production`.
