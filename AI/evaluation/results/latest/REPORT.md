# Laporan Evaluasi AI — latest

> **SINTETIS-SMOKE: hasil tidak mewakili foto kuliner nyata**

Dibuat: 2026-11-24T11:36:52+00:00 · Test: 36 sampel · per kelas: {'nasi-kuning-samarinda': 12, 'ayam-cincane': 12, 'amplang-samarinda': 12} · lingkungan: 16 CPU, cpu, torch 2.15.0+cpu

Waktu preprocessing (muat+resize) rata-rata: 0.6 ms/gambar (median 0.5).

| Model | Accuracy | Precision (macro) | Recall (macro) | Macro-F1 | Coverage | Abstain | Inferensi ms (rata2) | Salah / total |
|---|---|---|---|---|---|---|---|---|
| cnn:cnn | 0.417 | 0.295 | 0.417 | 0.343 | 0.750 | 9 | 7.9 | 21/36 |
| svm | 0.250 | 0.091 | 0.250 | 0.133 | 0.000 | 36 | 5.5 | 27/36 |

## cnn:cnn
Versi: `cnn-small_cnn-scratch-e25bb95a-e12`

Ambang confidence: 0.65 · coverage: 0.750 · abstain: 9 · akurasi prediksi diterima: 0.444

Per kelas (prediksi kandidat sebelum abstention):

| Kelas | Precision | Recall | F1 | Jumlah uji |
|---|---|---|---|---|
| nasi-kuning-samarinda | 0.000 | 0.000 | 0.000 | 12 |
| ayam-cincane | 0.286 | 0.500 | 0.364 | 12 |
| amplang-samarinda | 0.600 | 0.750 | 0.667 | 12 |

Confusion matrix (baris=sebenarnya, kolom=prediksi):

```
nasi-kuning-samarinda    0   12    0
  ayam-cincane    0    6    6
amplang-samarinda    0    3    9
```

Contoh salah klasifikasi (10 dari 21):

- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.6224)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.6227)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.6294)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8154)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8052)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8133)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8578)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.858)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8592)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g09_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.8523)

## svm
Versi: `svm-rbf-hsv+glcm-e25bb95a`

Ambang confidence: 0.65 · coverage: 0.000 · abstain: 36 · akurasi prediksi diterima: tidak ada prediksi diterima

Per kelas (prediksi kandidat sebelum abstention):

| Kelas | Precision | Recall | F1 | Jumlah uji |
|---|---|---|---|---|
| nasi-kuning-samarinda | 0.000 | 0.000 | 0.000 | 12 |
| ayam-cincane | 0.000 | 0.000 | 0.000 | 12 |
| amplang-samarinda | 0.273 | 0.750 | 0.400 | 12 |

Confusion matrix (baris=sebenarnya, kolom=prediksi):

```
nasi-kuning-samarinda    0    0   12
  ayam-cincane    0    0   12
amplang-samarinda    0    3    9
```

Contoh salah klasifikasi (10 dari 27):

- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g09_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3494)
