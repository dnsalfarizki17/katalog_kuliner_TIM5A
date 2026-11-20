# Spesifikasi manifest dataset (`AI/dataset/manifest.csv`)

Satu baris = satu foto. Berkas `manifest.template.csv` hanya berisi header; **tidak ada baris contoh** agar tidak ada data
rekaan yang tercampur. Salin menjadi `manifest.csv` lalu isi dengan data nyata kelompok.

| Kolom | Wajib | Isi | Aturan yang diperiksa `audit_dataset.py` |
|---|---|---|---|
| `filepath` | ya | Jalur relatif terhadap `AI/dataset/raw/`, mis. `<slug-kelas>/IMG_0001.jpg` | tidak boleh absolut / memuat `..`; berkas harus ada, dapat dibuka, ekstensi jpg/jpeg/png/webp; tidak boleh duplikat |
| `label` | ya | **slug** kategori dari `config/categories.json` | harus salah satu slug; bila foto berada di `raw/<slug>/`, folder harus sama dengan label |
| `group_id` | ya | Pengenal **objek/sesi/sumber** foto. Foto dengan `group_id` sama tidak pernah dipisah antar train/val/test | tidak boleh kosong; grup lintas kelas diperbolehkan (seluruh grup masuk satu split) |
| `source` | ya | Asal foto (mis. "dokumentasi pribadi anggota", "kontributor warung X"). Tuliskan apa adanya | tidak boleh kosong |
| `license` | ya | Kode dari `config/licenses.json` (CC-BY-4.0, CC-BY-SA-4.0, CC-BY-NC-4.0, CC0-1.0, IZIN-PEMILIK) | harus kode yang dikenal |
| `contributor` | dianjurkan | Pemilik/fotografer (nama/inisial yang disetujui). Jangan memuat data pribadi yang tidak perlu | peringatan bila kosong |
| `session` | opsional | Sesi pemotretan (tanggal/lokasi umum). Tidak boleh memuat koordinat GPS | — |
| `background` | dianjurkan | Jenis latar (mis. "meja kayu", "piring putih", "luar ruang") | peringatan bila < 2 latar per kelas |
| `notes` | opsional / wajib untuk `IZIN-PEMILIK` | Bukti/rujukan izin, catatan khusus | peringatan bila `IZIN-PEMILIK` tanpa catatan |

## Cara menentukan `group_id` (mencegah kebocoran data)
- Foto **hidangan fisik yang sama**, **sesi pemotretan yang sama**, atau **sumber/fotografer yang sama dengan latar yang sama**
  → `group_id` yang sama. Lebih baik grup terlalu besar daripada terlalu kecil.
- Foto yang hanya dipotret ulang dari sudut berbeda tetap satu grup.
- Duplikat persis (SHA-256) dan foto hampir-sama (dHash, jarak Hamming ≤ 5) digabung otomatis ke satu grup saat split,
  tetapi **jangan mengandalkan itu**: tetap isi `group_id` dengan benar.

## Persyaratan jumlah (proposal bagian 4)
- Tiga kelas hidangan (nama kelas = kategori final yang diputuskan kelompok).
- Test set independen ≥ 30 sampel total dan ≥ 10 per kelas — `make_splits.py` **gagal** bila tidak tercapai (tidak dilonggarkan diam-diam).
- Praktis: sedikitnya ~30 foto per kelas dari **≥ 5 grup berbeda per kelas** (idealnya jauh lebih banyak), termasuk latar berbeda
  dan hidangan yang mirip antar kelas (uji ketahanan).
- Data test tidak boleh dipakai memilih model/hiperparameter; hanya `evaluate.py` yang membaca test.

## Alur
```
python scripts/init_dataset.py                 # buat raw/<slug>/ + salin template manifest bila belum ada
# ... letakkan foto di raw/<slug>/, isi manifest.csv ...
python scripts/audit_dataset.py --manifest-only   # cek metadata dulu (opsional)
python scripts/audit_dataset.py                   # audit penuh (berkas, duplikat, lisensi, label)
python scripts/make_splits.py                     # split berbasis grup + mean/std dari train
python scripts/dataset_report.py                  # DATASET_REPORT.md untuk lampiran laporan
```
Foto di `raw/` tidak dikomit (ter-ignore); `manifest.csv`, `splits.csv`, `split_meta.json`, `audit_report.json` boleh dikomit
sebagai bukti reproduksibilitas **setelah memastikan tidak berisi data pribadi**.
