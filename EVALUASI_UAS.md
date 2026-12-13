# Evaluasi proyek terhadap soal UAS AI for Robotics

**Kesimpulan:** proyek sudah menghasilkan koordinat 3D dari kamera stereo, tetapi aplikasi utama masih menggerakkan pan–tilt berdasarkan posisi objek pada citra 2D. Dua syarat lain yang belum terpenuhi adalah pemilihan target tanpa klik dan penonaktifan pointer saat target hilang atau kedalaman tidak valid. Keberhasilan pointing minimal 80% **belum dapat dinilai** dari data yang tersedia.

Acuan: [soal UAS, halaman 1–2](Proyek%20UAS%20AI%20for%20Robotics.pdf). Penilaian berikut membedakan perilaku yang terlihat di kode, hasil yang sudah tercatat, dan hal yang hanya bisa dipastikan melalui pengujian perangkat.

## 1. Fungsi sistem

| Permintaan soal | Temuan pada proyek |
| --- | --- |
| Jetson Nano, kamera stereo, pan–tilt dua sumbu, minimal dua servo | [README](README.md) dan [dokumentasi integrasi](docs/ARDUINO_INTEGRATION.md) menjelaskan perangkat dan kendali dua servo melalui Uno. CSV mencatat dua sudut **perintah**; nilai itu tidak mengukur posisi fisik servo. |
| Mengenali minimal tiga target | [Konfigurasi HSV](src/config.py) mendefinisikan merah, hijau, dan biru. Metode warna diperbolehkan soal. Namun, seluruh rekaman CSV berlabel `GREEN`; belum ada rekaman setara untuk merah dan biru. |
| Kalibrasi intrinsik dan ekstrinsik, perhitungan disparity, serta koordinat XYZ relatif kamera | [Berkas kalibrasi stereo](calibration/stereo_calibration.npz) tersedia dan CSV berisi lima hasil XYZ. Ini menunjukkan keluaran 3D pernah tercatat. Ketepatannya pada pemasangan kamera sekarang belum dibuktikan dengan jarak acuan. |
| Menentukan pan–tilt dari XYZ dengan memperhitungkan perbedaan posisi kamera dan pointer | **Belum sesuai.** Di [aplikasi utama](src/main.py), hasil XYZ diberikan ke tampilan dan pencatatan; kendali aktuator menerima target dan ukuran citra. Offset kamera–pointer di konfigurasi masih nol. `POINTER_CALIBRATED = True` bukan hasil pengukuran transformasi. |
| Deteksi dan pointing otomatis tanpa intervensi manual | **Sebagian.** Pelacakan berjalan setelah pengguna mengeklik objek untuk memilih warna. Dari keadaan awal, aplikasi belum memilih sendiri target seperti yang diminta soal. |
| Tampilkan citra, deteksi, XYZ, jarak, sudut pan–tilt, dan status | Komponen tersebut ada pada tampilan aplikasi. `N/A` menyatakan hasil kedalaman tidak tersedia atau tidak valid. Status pointer dan sudut menunjukkan perintah perangkat lunak. |
| Hentikan gerak dan nonaktifkan pointer jika target hilang **atau** depth tidak valid | **Belum sesuai.** Saat target hilang, perintah gerak baru berhenti tetapi pointer tetap diperintahkan menyala pada konfigurasi bawaan. Saat objek masih terdeteksi dan depth tidak valid, pelacakan 2D masih dapat menggerakkan servo. |
| Laser Class 1 atau Class 2, atau LED pointer | Modul disebut dalam dokumentasi, tetapi bukti kelas dan daya unit yang dipakai belum ditunjukkan. Nama modul saja tidak menetapkan kelas laser. |

## 2. Pengujian minimum dan kriteria keberhasilan

[Hasil pengujian](output/hasil_pengujian.csv) berisi **5 rekaman, semuanya `GREEN`**, dengan status depth `valid` dan estimasi Z sekitar **41,2–70,2 cm**. Angka tersebut adalah estimasi kamera, bukan jarak aktual yang diukur manual.

| Permintaan soal | Bukti yang masih kurang |
| --- | --- |
| Seluruh target pada ≥3 jarak, ≥3 posisi horizontal, dan ≥2 ketinggian; ≥5 percobaan pointing per kombinasi yang dipilih | Kolom jarak aktual, posisi, tinggi, dan nomor percobaan kosong. Lima rekaman total tidak membuktikan lima ulangan per kombinasi. Angka 30, 60, dan 100 cm di soal adalah contoh jarak, bukan tiga nilai wajib. |
| Bandingkan Z stereo dengan Z aktual; hitung error absolut dan rata-ratanya | Tidak ada pasangan nilai Z stereo dan Z aktual dalam CSV. Karena itu, error absolut per percobaan dan rata-rata error belum dapat dihitung. |
| Ukur jarak titik pointer ke pusat target (cm) dan persentase percobaan yang mengenai area target; ambang keberhasilan ≥80% | Kolom batas area, `pointing_error_cm`, dan `kena_target` kosong. Belum ada dasar untuk menghitung persentase keberhasilan atau menyatakan hasilnya di bawah maupun di atas 80%. |
| Ukur waktu sejak deteksi sampai pointer mencapai tujuan; uji target berpindah dan hilang | `waktu_respons_s` kosong. `umur_depth_s` adalah umur sampel stereo, bukan waktu respons mekanik. CSV juga belum menunjukkan hasil skenario perpindahan atau kehilangan target. |
| Bandingkan pointing monocular dan stereo dengan kalibrasi yang sesuai | Belum ada hasil percobaan berpasangan untuk kedua metode. Mengikuti piksel pada citra kiri sambil menampilkan XYZ bukan perbandingan dua metode terkalibrasi. |
| Analisis hubungan jarak, akurasi depth, dan pointing error | [Skrip ringkasan](scripts/ringkasan_pengujian.py) tersedia, tetapi data jarak aktual dan kedua jenis error belum lengkap untuk menghasilkan analisis tersebut. |

## 3. Kelengkapan pengumpulan

- **README, kode, dan dependensi:** sudah ada petunjuk penggunaan, cara kerja, wiring, instalasi, dan pustaka utama. Soal menerima dokumentasi dependensi sebagai alternatif `requirements.txt`; ROS/ROS 2 juga opsional. Yang belum terverifikasi adalah reproduksi pada instalasi bersih Ubuntu 18.04 dengan versi JetPack dan OpenCV yang dipakai kelompok.
- **Gambar dan mekanik:** [folder gambar](docs/gambar/) sudah berisi satu skema wiring, empat foto rangkaian, dan lima gambar pengujian. Belum terlihat diagram arsitektur tersendiri yang menunjukkan aliran data dan kendali, atau dokumentasi mekanik berlabel yang menjelaskan posisi relatif kamera, sumbu pan–tilt, dan pointer.
- **Kalibrasi dan metode:** berkas kalibrasi kamera tersedia; parameter transformasi kamera–pointer hasil pengukuran belum terdokumentasi. Penjelasan metode di laporan perlu membedakan kendali 2D yang berjalan dari kendali berbasis XYZ yang diminta.
- **Hasil dan video:** README menampilkan data CSV, foto, dan tautan video pengujian. Tabel belum memuat metrik minimum di atas.
- **Kelompok dan pengumpulan:** belum ditemukan tabel berisi nama/NIM, peran, dan persentase kontribusi untuk 3–5 anggota. Akses publik GitHub dan pengiriman URL melalui Collabor oleh **setiap anggota** tidak dapat dipastikan dari salinan lokal.

Evaluasi ini berdasarkan isi repositori, bukan pengujian ulang perangkat. Foto dan hasil XYZ merupakan bukti yang sudah tersedia, tetapi tidak menggantikan pengukuran jarak aktual, waktu respons, atau hasil kena/tidak kena per percobaan.
