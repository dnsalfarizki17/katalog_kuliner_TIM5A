# IPFS_DOCUMENTATION

Layanan: `backend/app/services/ipfs.py`. Penyedia dipilih lewat `IPFS_PROVIDER`.

| Penyedia | Status | Keterangan |
|---|---|---|
| `local` | **teruji** | HANYA pengembangan. Menyimpan berkas di `storage/ipfs-local/` dengan CIDv1 (raw, sha2-256). **Bukan pinning ke jaringan IPFS publik**: CID tidak terjangkau dari gateway publik. UI verifikasi menampilkan peringatan ini. CID dapat berbeda dari `ipfs add` biasa untuk berkas >256 KiB. |
| `kubo` | kode ditulis, **belum diuji terhadap node sungguhan** | `POST /api/v0/add?pin=true&cid-version=1&raw-leaves=true`. Teruji hanya jalur gagalnya (node mati -> 503 `ipfs_unavailable`, status tetap `approved`). |
| `pinata` | kode ditulis, **belum diuji** | `pinFileToIPFS` dengan JWT (`IPFS_PINATA_JWT`). |

## Alur
1. Foto sudah divalidasi/disanitasi saat upload (tanpa EXIF/GPS).
2. `publish/prepare`: foto -> CID foto; membuat metadata JSON deterministik (kunci terurut) memuat `image: ipfs://<CID foto>`; metadata -> CID metadata; `token_uri = ipfs://<CID metadata>`.
3. `dishes.metadata_cid`, `metadata_sha256`, `dish_images.cid` disimpan di database; CID dikirim ke kontrak sebagai `tokenURI`.
4. Jika IPFS gagal, status karya tetap `approved` dan tidak ada transaksi yang disiapkan.

## Skema metadata (`katalog-kuliner/metadata/v1`)
`name`, `description` (cerita yang ditinjau), `image`, `image_mime`, `attributes` (ID Karya, Kategori, Asal Daerah), dan `properties`: `work_id`, `category{slug,name,provisional}`, `origin_region`, `creator{address, attribution_name}` (nama hanya jika ada persetujuan publikasi), `facts[]` (jenis, teks, sumber), `sources[]`, `license{code,name,url,permission_note}`, `ai_assistance{category_prediction, story{llm_assisted, provider, model, version}, note}`, `demo`. Tidak memuat email, kata sandi, catatan internal kurator, atau lokasi. Teruji: metadata tidak mengandung karakter `@`.

## Pinning dan ketersediaan
- CID tidak menjamin berkas tersedia; konten publik tidak menjadi privat karena UI dibatasi. Jangan mengunggah data sensitif.
- Strategi: gunakan `kubo` (node sendiri dengan pin) atau `pinata`; simpan CID di database; pertimbangkan pin ganda. Halaman verifikasi menyediakan "Periksa berkas IPFS": mengambil metadata dari CID dan membandingkan sha256 dengan yang tercatat -> `ok` / `changed` / `unreachable`. Hasil `changed`/`unreachable` tidak mengubah bukti on-chain, tetapi ditampilkan sebagai peringatan terpisah.
- Catatan: pengecekan integritas membandingkan sha256 isi dengan yang disimpan di database; CID yang dihitung oleh node Kubo/Pinata tidak dihitung ulang secara lokal.
