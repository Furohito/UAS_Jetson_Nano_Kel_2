# Status persyaratan proyek UAS

Dokumen ini membedakan kemampuan kode dari bukti pengujian. Tidak ada klaim
bahwa seluruh syarat UAS sudah terpenuhi. Rujukan: `Proyek UAS AI for Robotics.pdf`.

## Penyimpangan yang diketahui

1. **Pan–tilt berbasis 3D dan transformasi kamera–pointer:** aplikasi utama
   mengendalikan servo dari posisi piksel 2D, bukan dari XYZ. Offset default
   nol dan belum membuktikan kalibrasi transformasi mekanik. Perhitungan stereo
   masih digunakan untuk menampilkan jarak dan XYZ, tidak untuk kendali servo.
2. **Kondisi aman saat target hilang atau depth invalid:** saat target hilang
   tidak ada perintah gerak baru, tetapi laser default tetap menyala. Servo
   masih mengikuti target secara 2D meskipun depth invalid. Ini tidak sesuai
   soal. Firmata tanpa watchdog juga tidak menjamin laser mati ketika host
   macet atau USB terlepas.
3. **Operasi tanpa intervensi manual:** pengguna harus mengklik warna target
   sebelum tracking; ini bukan alur sepenuhnya otomatis.
4. **Perbandingan monocular–stereo:** pengujian pembanding yang dikalibrasi
   dan hasil perbandingannya belum tersedia. Mode tracking 2D saat ini tidak
   boleh dianggap sebagai metode monocular yang telah terkalibrasi.

## Ada dalam kode atau data, tetapi perlu dibuktikan pada perangkat

- Deteksi tiga warna, tracking servo dua sumbu, rectification stereo,
  disparity serta estimasi XYZ sudah diimplementasikan. Diperlukan pengujian
  hardware dan pencahayaan untuk membuktikan ketiganya bekerja andal.
- File kalibrasi stereo tersedia, tetapi kecocokan dengan kamera, pemasangan,
  orientasi dan resolusi saat ini harus diverifikasi.
- Kelas, daya, fungsi pin dan keamanan laser KY-008 belum diverifikasi oleh
  kode; hindari mata dan permukaan reflektif.
- Akurasi jarak dan target keberhasilan pointing **minimal 80%** belum
  terbukti. Saat pengujian software terakhir, dua tes stereo yang memakai
  kalibrasi proyek gagal; penyebabnya perlu diselidiki pada dataset yang tepat.
- Center servo adalah perintah tanpa umpan balik, bukan bukti posisi mekanik.

## Pengujian dan dokumen yang masih perlu dilengkapi

- Data seluruh target pada setidaknya tiga jarak, tiga posisi horizontal dan
  dua ketinggian; minimal lima percobaan pointing per kombinasi yang dipilih.
- Jarak aktual, error absolut/rata-rata, pointing error cm, success rate, waktu
  respons, serta uji perpindahan dan hilangnya target.
- Gambar arsitektur, rangkaian dan mekanik, transformasi kamera–pointer hasil
  kalibrasi, foto/screenshot, video dan tabel tugas anggota kelompok.
- Pastikan README/dependensi dan hasil eksperimen aktual dapat direproduksi;
  verifikasi repo GitHub publik serta proses pengumpulan sesuai instruksi UAS.

Jangan mengisi hasil pengujian atau mengklaim kepatuhan tanpa bukti nyata.
