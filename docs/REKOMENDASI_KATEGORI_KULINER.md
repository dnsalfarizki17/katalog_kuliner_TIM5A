# REKOMENDASI TIGA KATEGORI KULINER LOKAL FINAL
**Katalog Pengetahuan Kuliner Lokal Terpadu**  
**Kelompok 7 — Tema P7 (AI + Blockchain)**  
*D4 Teknik Informatika Multimedia, Politeknik Negeri Samarinda*

---

## 1. Latar Belakang & Persyaratan Akademik

Berdasarkan proposal kelompok dan spesifikasi arsitektur AI:
1. Sistem membutuhkan **3 kelas kategori hidangan lokal** yang khas dari Samarinda / Kalimantan Timur.
2. Label `slug` pada berkas `config/categories.json` akan menjadi label kelas pada model klasifikasi (CNN & SVM) dan basis data katalog.
3. Proposal mensyaratkan:
   - Perbedaan fitur visual (warna HSV dan tekstur GLCM) harus cukup tegas agar model machine learning dapat membedakannya secara objektif.
   - Ketersediaan sampel foto di lapangan harus melimpah agar kelompok dapat mengumpulkan minimal 30 foto per kelas (total ≥90 foto) dengan minimal 5 grup variasi (*group_id*) per kelas tanpa kesulitan izin hak cipta.
   - Sumber literatur/fakta sejarah kuliner harus dapat dipertanggungjawabkan (bukan karangan).

---

## 2. Analisis Perbandingan Kandidat Kuliner

Berikut adalah 3 kandidat hidangan unggulan yang direkomendasikan beserta analisis kelayakannya:

| Parameter | Kandidat 1: **Nasi Kuning Samarinda** | Kandidat 2: **Ayam Cincane** | Kandidat 3: **Amplang Samarinda** |
|---|---|---|---|
| **Kategori Hidangan** | Makanan Utama / Olahan Nasi | Lauk Tradisional Berbumbu | Kudapan / Olahan Ikan Tradisional |
| **Karakteristik Visual Utama** | Warna kuning menyala (kunyit) pada butiran nasi, kontras dengan saus bumbu habang (merah pekat), serundeng cokelat, dan telur/ikan haruan. | Permukaan daging ayam merah kecokelatan dengan aksen gosong bakar (*charred*), lumuran bumbu rempah merah kental berminyak. | Bentuk lonjong / kuku macan, warna monokromatik krem keputihan atau cokelat muda kering, tanpa saus/kuah. |
| **Diferensiasi Fitur HSV (Warna)** | Puncak distribusi kuat pada pita **Kuning** (Hue 20–30°) dan **Merah Tua** (Hue 0–10°). | Puncak distribusi dominan pada pita **Merah-Oranye** (Hue 5–15°) dengan saturasi dan *value* bervariasi karena efek pemanggangan. | Distribusi warna terpusat pada saturasi rendah (*low saturation*) dengan nilai kecerahan tinggi (*high value*). |
| **Diferensiasi Fitur GLCM (Tekstur)** | Tekstur butiran kasar dengan kontras tinggi (*high dissimilarity*) antara nasi dan lauk habang. | Tekstur serat daging kasar bergelombang dengan homogenitas sedang. | Tekstur berpori halus, kering, padat, dan relatif seragam (*high homogeneity, low dissimilarity*). |
| **Aksesibilitas Pengambilan Foto** | **Sangat Tinggi**: Dapat ditemukan di seluruh penjuru kota, khususnya kawasan Kampung Nasi Kuning Jl. Lambung Mangkurat (buka 24 jam). | **Sangat Tinggi**: Tersedia di berbagai rumah makan khas Banjar/Kutai di Samarinda (RM Acil Inen, RM Torani, warung tenda). | **Sangat Tinggi**: Tersedia di seluruh sentra oleh-oleh khas Samarinda (Jl. Slamet Riyadi, Tepian Mahakam) dan mudah dibeli untuk sesi pemotretan mandiri di berbagai kondisi cahaya. |
| **Kepemilikan Hak Cipta & Etika Data** | Mahasiswa dapat memotret sendiri hidangan yang dibeli langsung tanpa melanggar hak cipta pihak ketiga. | Mahasiswa dapat memotret sendiri hidangan saat memesan/memasak. | Produk dapat dibawa ke studio/ruang foto mini kampus untuk pemotretan multi-sudut (*multi-angle, multi-session*). |
| **Dukungan Fakta Sejarah & Budaya** | Memiliki sejarah akulturasi budaya Banjar di Samarinda, tradisi sarapan dan kuliner malam warga tepian. | Kuliner kehormatan Kesultanan Kutai Kartanegara Ing Martadipura untuk upacara adat dan penyambutan tamu. | Warisan kuliner khas pesisir Mahakam sejak dekade 1970-an berbahan dasar ikan pipih/belida dan haruan. |

---

## 3. Rekomendasi Struktur `config/categories.json`

Jika rekomendasi ini disepakati oleh kelompok, berikut adalah usulan konfigurasi final:

```json
{
  "_comment": "Kategori kuliner lokal resmi Kelompok 7 (Samarinda/Kalimantan Timur). Disahkan untuk dataset, pelatihan model CNN/SVM, dan katalog web.",
  "provisional": false,
  "categories": [
    {
      "slug": "nasi-kuning-samarinda",
      "name": "Nasi Kuning Samarinda",
      "description": "Olahan nasi berbumbu kunyit khas Samarinda yang disajikan dengan bumbu habang (cabai merah kering manis-gurih), serundeng kelapa, serta lauk ikan haruan atau telur."
    },
    {
      "slug": "ayam-cincane",
      "name": "Ayam Cincane",
      "description": "Hidangan tradisional khas masyarakat Kutai dan Samarinda berupa daging ayam kampung yang dibakar dengan lumuran bumbu rempah merah asam-pedas-gurih."
    },
    {
      "slug": "amplang-samarinda",
      "name": "Amplang Samarinda",
      "description": "Kudapan kerupuk renyah tradisional khas pesisir Mahakam berbahan dasar tepung tapioka dan lumatan daging ikan lokal (tenggiri atau haruan)."
    }
  ]
}
```

---

## 4. Keuntungan Teknis bagi Pipeline AI

1. **Mencegah Kebingungan Model (*Misclassification*):** Ketiga hidangan memiliki perbedaan fisik yang sangat ekstrem (Nasi berkuah habang vs Daging ayam bakar berlemak vs Kerupuk ikan kering krem). Hal ini memudahkan CNN dan SVM mencapai akurasi dan F1-Score yang tinggi secara objektif tanpa *overfitting*.
2. **Koleksi Dataset Mandiri yang Cepat:** Mahasiswa tidak perlu mengunduh foto ilegal dari internet. Dengan modal 1 porsi nasi kuning, 1 porsi ayam cincane, dan 1 bungkus amplang, kelompok sudah bisa mengambil 15–20 foto variasi awal (berbagai sudut, jarak dekat/makro, pencahayaan alami dan lampu, piring berbeda).

---

> [!NOTE]
> Dokumen ini bersifat **rekomendasi teknis**. Konfigurasi final di `config/categories.json` **hanya akan diperbarui setelah pengguna / kelompok memberikan persetujuan eksplisit**.
