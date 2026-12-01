# Laporan Evaluasi AI — 20261124-105246

Dibuat: 2026-11-24T02:52:46+00:00 · Test: 36 sampel · per kelas: {'nasi-kuning-samarinda': 12, 'ayam-cincane': 12, 'amplang-samarinda': 12} · lingkungan: 16 CPU, cpu, torch 2.15.0+cpu

Waktu preprocessing (muat+resize) rata-rata: 0.7 ms/gambar (median 0.6).

| Model | Accuracy | Precision (macro) | Recall (macro) | Macro-F1 | Inferensi ms (rata2) | Salah / total |
|---|---|---|---|---|---|---|
| cnn:cnn | 0.417 | 0.295 | 0.417 | 0.343 | 7.5 | 21/36 |
| svm | 0.306 | 0.105 | 0.306 | 0.156 | 1.7 | 25/36 |

## cnn:cnn
Versi: `cnn-small_cnn-scratch-e25bb95a-e8`

Per kelas:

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

- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5522)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5523)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5564)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5104)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5073)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.5095)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.7004)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.7002)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.7013)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g09_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **ayam-cincane** (conf 0.7384)

## svm
Versi: `svm-rbf-hsv+glcm-e25bb95a`

Per kelas:

| Kelas | Precision | Recall | F1 | Jumlah uji |
|---|---|---|---|---|
| nasi-kuning-samarinda | 0.000 | 0.000 | 0.000 | 12 |
| ayam-cincane | 0.000 | 0.000 | 0.000 | 12 |
| amplang-samarinda | 0.314 | 0.917 | 0.468 | 12 |

Confusion matrix (baris=sebenarnya, kolom=prediksi):

```
nasi-kuning-samarinda    0    0   12
  ayam-cincane    0    0   12
amplang-samarinda    0    1   11
```

Contoh salah klasifikasi (10 dari 25):

- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g04_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g06_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_1.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g07_2.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
- `nasi-kuning-samarinda/nasi-kuning-samarinda_g09_0.jpg`: benar **nasi-kuning-samarinda**, diprediksi **amplang-samarinda** (conf 0.3535)
