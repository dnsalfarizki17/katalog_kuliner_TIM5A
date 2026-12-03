# Laporan Evaluasi AI — latest

> **Evaluasi Dataset Nyata Kelompok 7 (MobileNetV2 Finetune vs SVM)**

Dibuat: 2026-12-03T08:46:11+00:00 · Test: 30 sampel · per kelas: {'nasi-kuning-samarinda': 10, 'ayam-cincane': 10, 'amplang-samarinda': 10} · lingkungan: 16 CPU, cpu, torch 2.15.0+cpu

Waktu preprocessing (muat+resize) rata-rata: 5.6 ms/gambar (median 5.1).

| Model | Accuracy | Precision (macro) | Recall (macro) | Macro-F1 | Coverage | Abstain | Inferensi ms (rata2) | Salah / total |
|---|---|---|---|---|---|---|---|---|
| cnn:mobilenet_v2 | 1.000 | 1.000 | 1.000 | 1.000 | 0.900 | 3 | 12.7 | 0/30 |
| svm | 0.800 | 0.832 | 0.800 | 0.794 | 0.367 | 19 | 5.6 | 6/30 |

## cnn:mobilenet_v2
Versi: `cnn-mobilenet_v2-finetune-c1f8be0f-e16`

Ambang confidence: 0.65 · coverage: 0.900 · abstain: 3 · akurasi prediksi diterima: 1.000

Per kelas (prediksi kandidat sebelum abstention):

| Kelas | Precision | Recall | F1 | Jumlah uji |
|---|---|---|---|---|
| nasi-kuning-samarinda | 1.000 | 1.000 | 1.000 | 10 |
| ayam-cincane | 1.000 | 1.000 | 1.000 | 10 |
| amplang-samarinda | 1.000 | 1.000 | 1.000 | 10 |

Confusion matrix (baris=sebenarnya, kolom=prediksi):

```
nasi-kuning-samarinda   10    0    0
  ayam-cincane    0   10    0
amplang-samarinda    0    0   10
```

Contoh salah klasifikasi (0 dari 0):

- (tidak ada)

## svm
Versi: `svm-rbf-hsv+glcm-c1f8be0f`

Ambang confidence: 0.65 · coverage: 0.367 · abstain: 19 · akurasi prediksi diterima: 1.000

Per kelas (prediksi kandidat sebelum abstention):

| Kelas | Precision | Recall | F1 | Jumlah uji |
|---|---|---|---|---|
| nasi-kuning-samarinda | 1.000 | 0.600 | 0.750 | 10 |
| ayam-cincane | 0.727 | 0.800 | 0.762 | 10 |
| amplang-samarinda | 0.769 | 1.000 | 0.870 | 10 |

Confusion matrix (baris=sebenarnya, kolom=prediksi):

```
nasi-kuning-samarinda    6    3    1
  ayam-cincane    0    8    2
amplang-samarinda    0    0   10
```

Contoh salah klasifikasi (6 dari 6):

- `nasi-kuning-samarinda/017.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5071)
- `nasi-kuning-samarinda/022.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.4988)
- `nasi-kuning-samarinda/031.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3974)
- `nasi-kuning-samarinda/037.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.615)
- `ayam-cincane/007.jpg`: benar **ayam-cincane**, diprediksi **amplang-samarinda** (conf 0.6243)
- `ayam-cincane/016.jpg`: benar **ayam-cincane**, diprediksi **amplang-samarinda** (conf 0.5353)
