# AI_DOCUMENTATION

## Status jujur
| Bagian | Kode | Dijalankan pada data nyata |
|---|---|---|
| Audit dataset, split berbasis grup, preprocessing | selesai, 11 tes | **belum** — tidak ada dataset foto kuliner di repositori |
| CNN (train/val/checkpoint/inferensi) | selesai | **belum dilatih pada data nyata** |
| SVM (HSV + GLCM) | selesai | **belum dilatih pada data nyata** |
| Evaluasi + eksperimen frozen vs fine-tuned | selesai | **tidak ada angka evaluasi**; seluruh angka akan berasal dari eksperimen nyata |
| LLM + 10 skenario | selesai (runner + guardrail) | **belum dijalankan**: belum ada API key/penyedia yang disahkan |
Tes pipeline memakai data SINTETIS berlabel SMOKE (bentuk dan warna acak). Angka dari data itu hanya membuktikan kode berjalan dan **tidak dilaporkan sebagai hasil**.

## Prasyarat yang harus dipenuhi kelompok
1. ~~Menetapkan tiga kategori di `config/categories.json`~~ → **SELESAI (22 Nov 2026)**: Tiga kategori resmi telah dikunci (Class 0: `nasi-kuning-samarinda`, Class 1: `ayam-cincane`, Class 2: `amplang-samarinda`) dengan `provisional: false`.
2. Mengumpulkan foto berizin: `AI/dataset/raw/<slug>/*.jpg` + `AI/dataset/manifest.csv` dengan kolom `filepath,label,group_id,source,license,contributor,notes`. `group_id` = objek/sesi/sumber yang sama (satu hidangan yang difoto berkali-kali = satu grup). Disarankan minimal ±15 grup per kelas agar test ≥10 sampel/kelas tanpa kebocoran. Detail panduan ada di `AI/dataset/README.md`.
3. Bobot pralatih (opsional, untuk frozen/fine-tune): unduh sendiri di mesin berinternet (lingkungan pengembangan ini memblokir pytorch.org/huggingface), catat sumber/versi/lisensi dengan `--weights-source`.

## Alur perintah (dari root repositori, `.venv` aktif)
```
python AI/scripts/audit_dataset.py          # periksa berkas, duplikat, label, metadata -> dataset/audit_report.json
python AI/scripts/make_splits.py            # split grup-aware + mean/std dari TRAIN -> splits.csv, models/preprocess.json
python AI/scripts/train_svm.py              # -> models/svm.joblib
python AI/scripts/train_cnn.py --arch small_cnn --mode scratch --epochs 30        # -> models/cnn.pt
python AI/scripts/run_experiment.py --arch resnet18 --weights-path W.pth --weights-source "..."   # frozen vs finetune
python AI/scripts/evaluate.py --cnn cnn=AI/models/cnn.pt --svm AI/models/svm.joblib   # satu-satunya yang membaca test
uvicorn service.app:app --app-dir AI --port 8100      # AI service
```

## Jaminan validitas yang diimplementasikan (dan diuji)
- **Split berbasis grup:** foto dengan `group_id` sama tidak pernah terpisah; duplikat persis (sha256) dan hampir-duplikat (dHash, Hamming ≤5) digabung ke satu grup efektif. Tes: tidak ada grup lintas split; split reproduksibel dengan seed sama.
- **Test independen minimal:** `make_splits.py` dan `evaluate.py` gagal jika test <30 atau ada kelas <10; tidak dilonggarkan otomatis.
- **Test tidak dipakai memilih model:** skrip training hanya membaca baris train/val (tes: berkas test dihapus, training tetap berhasil). Checkpoint dan hyperparameter SVM dipilih dari macro-F1 **validasi**.
- **Augmentasi hanya train** (RandomResizedCrop, flip, color jitter); resize/normalisasi sama untuk CNN dan SVM; mean/std dipelajari dari train saja.
- **Split sama untuk CNN dan SVM:** `evaluate.py` menolak checkpoint/model yang hash `splits.csv`-nya berbeda.
- **Frozen/fine-tune** wajib bobot pralatih lokal; `frozen` tanpa bobot ditolak (bobot acak yang dibekukan tidak bermakna).

## Model
- **CNN:** `small_cnn` (4 blok konv+BN, GAP, dropout), atau `resnet18`/`mobilenet_v3_small` (transfer learning). AdamW, cross-entropy berbobot kelas + label smoothing 0,05, cosine LR, early stopping. Checkpoint memuat arsitektur, kelas, mean/std, metrik validasi, seed, asal bobot, hash split, versi torch. Keluaran: kategori + confidence (softmax) — saran, bukan kepastian.
- **SVM:** histogram HSV (8×4×4) + GLCM (32 level, jarak 1 & 3, 4 sudut; contrast, dissimilarity, homogeneity, energy, correlation, ASM; mean & std lintas sudut) -> StandardScaler -> SVC RBF (probabilitas, class_weight balanced); grid C×gamma dengan `PredefinedSplit` (validasi).
- Model **tidak** menyimpulkan gizi, alergi, atau keamanan makanan.

## Evaluasi (`evaluate.py`)
Menulis `evaluation/results/<run>/results.json`, `REPORT.md`, `confusion_*.png`: accuracy, precision/recall (macro dan per kelas), macro-F1, confusion matrix, jumlah sampel per kelas, waktu preprocessing (muat+resize), waktu inferensi per gambar (CNN: normalisasi+forward; SVM: ekstraksi fitur+prediksi, rata-rata & median), daftar salah klasifikasi, lingkungan (CPU/torch). Angka waktu bergantung perangkat dan dilaporkan beserta spesifikasinya.

## AI Service (`AI/service/app.py`)
`GET /health` (status model, versi, galat), `POST /reload`, `POST /classify` (multipart `file`). `mode` selalu `real`. Tanpa checkpoint -> 503 dengan alasan. Checkpoint yang kelasnya berbeda dari `config/categories.json` ditolak. Backend memetakan 503 menjadi pesan "AI tidak tersedia" dan pengajuan tetap dapat dilanjutkan manual.

## LLM
`backend/app/services/llm.py`. Penyedia: `anthropic`, `openai_compatible` (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL`); tanpa konfigurasi -> pesan jelas, tidak ada klaim berjalan.
- Konteks: hanya fakta katalog + sumbernya, dibungkus `<fakta_katalog>` dan diperlakukan sebagai data (anti prompt-injection).
- Ditolak sebelum memanggil LLM: fakta <2; arahan menyangkut gizi/kalori/alergi/kehalalan/keamanan pangan (penjaga berbasis kata kunci — heuristik, bukan jaminan; kata kunci perlu diperluas bila ditemukan celah).
- Arahan di luar katalog: model diperintah membalas `TIDAK_DIDUKUNG_KATALOG: …`; dicatat sebagai `refused`, tidak dapat diterima menjadi cerita.
- Setiap versi menyimpan prompt sistem, prompt pengguna, konteks, parameter, penyedia, nama model, pembuat. Draf baru menjadi cerita karya hanya setelah manusia menekan "Terima" (boleh menyunting); metadata IPFS mencatat `story.llm_assisted`.
- Skenario uji: `AI/evaluation/llm_scenarios.json` (10: 1 draf, 1 fakta, 1 relevansi, 2 multi-turn, 2 di luar konteks, 1 tanpa dukungan katalog, 1 topik terlarang, 1 injeksi). `python AI/scripts/run_llm_scenarios.py` menulis jawaban mentah + pemeriksaan mekanis + `REVIEW.md` untuk penilaian manusia. `--dry-run` hanya menguji mekanisme dengan penyedia palsu dan bukan evaluasi. Logika guardrail teruji otomatis (`backend/tests/test_llm.py`, penyedia palsu).
