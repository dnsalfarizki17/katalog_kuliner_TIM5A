# AI_DOCUMENTATION

## Status jujur
| Bagian | Kode | Dijalankan pada data nyata |
|---|---|---|
| Deteksi makanan Gemini Vision (`gemini-2.5-flash`) | terintegrasi dengan structured output dan validasi gambar | **belum diuji live** karena `GEMINI_API_KEY` belum dikonfigurasi |
| CNN/SVM: audit dataset, split, training, dan evaluasi | tersedia sebagai pipeline eksperimen/legacy | **belum dilatih pada foto kuliner nyata**; tidak dimuat oleh service inference |
| LLM + 10 skenario | selesai (runner + guardrail) | **belum dijalankan**: belum ada API key/penyedia yang disahkan |
Tes pipeline CNN/SVM memakai data SINTETIS berlabel SMOKE (bentuk dan warna acak). Angka dari data itu hanya membuktikan kode legacy berjalan dan **tidak dilaporkan sebagai hasil**.

## Prasyarat klasifikasi foto
1. Isi `GEMINI_API_KEY` di `.env` lokal. Key berawalan `AQ.` mengaktifkan Vertex AI Express Mode tanpa project/location; key `AIza` memakai Gemini API standar. Jangan commit atau membagikan key.
2. Service tidak memerlukan dataset foto, checkpoint CNN, maupun training lokal. Foto yang diklasifikasikan dikirim ke layanan Google Gemini.
3. Tiga kategori katalog tetap ditetapkan di `config/categories.json` (`provisional: false`); klasifikasi yang tidak cocok dengan tiga kategori tidak dipaksakan ke salah satu slug.

## Menjalankan AI service
Jalankan dari root repositori dengan virtual environment aktif dan `.env` berisi key:
```
uvicorn service.app:app --app-dir AI --port 8100
```
`GET /health` dan `GET /status` mengembalikan kontrak readiness Gemini yang sama; tanpa key, statusnya `not_configured` dan `legacy_models_loaded: false`. `status: ok` memastikan client/schema terinisialisasi; `api_verified` baru bernilai true setelah inferensi provider sukses. Error provider terakhir membuat status `degraded` dan tetap dapat dicoba ulang. `POST /classify` menerima multipart `file`. Endpoint mengembalikan analisis terstruktur (`is_food`, `food_name`, `confidence`, `description`, `estimated_calories`) dan saran slug kategori bila cocok.

## Pipeline dataset CNN/SVM (eksperimen legacy, bukan jalur inference)
Perintah berikut hanya untuk eksperimen/training terpisah; hasilnya tidak dimuat oleh service Gemini:
```
python AI/scripts/audit_dataset.py          # periksa berkas, duplikat, label, metadata -> dataset/audit_report.json
python AI/scripts/make_splits.py            # split grup-aware + mean/std dari TRAIN -> splits.csv, models/preprocess.json
python AI/scripts/train_svm.py              # -> models/svm.joblib
python AI/scripts/train_cnn.py --arch small_cnn --mode scratch --epochs 30        # -> models/cnn.pt
python AI/scripts/run_experiment.py --arch resnet18 --weights-path W.pth --weights-source "..."   # frozen vs finetune
python AI/scripts/evaluate.py --cnn cnn=AI/models/cnn.pt --svm AI/models/svm.joblib   # satu-satunya yang membaca test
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
- Client dibuat berdasarkan prefix key: `AQ.` untuk Vertex AI Express Mode, `AIza` untuk Gemini API standar. Tidak mengisi project atau location secara manual.
- Menggunakan `gemini-2.5-flash` dengan JSON schema ketat. Foto JPEG/PNG/WebP divalidasi sebelum dikirim; ukuran dan resolusi dibatasi.
- Key `AQ.` yang lolos inisialisasi client belum membuktikan API provider aktif. Jika request mengembalikan HTTP 403 tentang `aiplatform.googleapis.com`, aktifkan Vertex AI API untuk project yang terkait dengan key lalu panggil `POST /reload`; detail 403 diteruskan setelah penyensoran key dan project ID.
- Nasi kuning tetap diprioritaskan bila terlihat nasi kuning meski ada lauk merah. `confidence` adalah penilaian visual, bukan probabilitas terkalibrasi; kandidat lokal di bawah 70% menjadi `uncertain`.
- Status mencakup `classified`, `uncertain`, `not_food`, dan `other_food`. `429` serta gangguan provider diterjemahkan ke pesan Bahasa Indonesia; error provider mempertahankan kode HTTP dan detail teknis yang sudah disanitasi dari key/proyek. CNN/SVM lama tidak dimuat.
- Backend menyimpan detail analisis pada prediksi, menjaga bentuk endpoint classify untuk UI, dan meneruskan `429` sebagai rate limit; tanpa konfigurasi AI, pengajuan manual tetap dimungkinkan.

## LLM
`backend/app/services/llm.py`. Penyedia: `anthropic`, `openai_compatible` (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL`); tanpa konfigurasi -> pesan jelas, tidak ada klaim berjalan.
- Konteks: hanya fakta katalog + sumbernya, dibungkus `<fakta_katalog>` dan diperlakukan sebagai data (anti prompt-injection).
- Ditolak sebelum memanggil LLM: fakta <2; arahan menyangkut gizi/kalori/alergi/kehalalan/keamanan pangan (penjaga berbasis kata kunci — heuristik, bukan jaminan; kata kunci perlu diperluas bila ditemukan celah).
- Arahan di luar katalog: model diperintah membalas `TIDAK_DIDUKUNG_KATALOG: …`; dicatat sebagai `refused`, tidak dapat diterima menjadi cerita.
- Setiap versi menyimpan prompt sistem, prompt pengguna, konteks, parameter, penyedia, nama model, pembuat. Draf baru menjadi cerita karya hanya setelah manusia menekan "Terima" (boleh menyunting); metadata IPFS mencatat `story.llm_assisted`.
- Skenario uji: `AI/evaluation/llm_scenarios.json` (10: 1 draf, 1 fakta, 1 relevansi, 2 multi-turn, 2 di luar konteks, 1 tanpa dukungan katalog, 1 topik terlarang, 1 injeksi). `python AI/scripts/run_llm_scenarios.py` menulis jawaban mentah + pemeriksaan mekanis + `REVIEW.md` untuk penilaian manusia. `--dry-run` hanya menguji mekanisme dengan penyedia palsu dan bukan evaluasi. Logika guardrail teruji otomatis (`backend/tests/test_llm.py`, penyedia palsu).
