# UAS_Jetson_Nano_Kel_2

## Cara kerja singkat

Jetson Nano membaca dua kamera. Pengguna mengeklik benda merah, hijau, atau biru pada pratinjau. OpenCV mencari area dengan warna tersebut pada citra kiri. Jika ada dua benda sewarna, program memilih area terbesar, sehingga kotak deteksi bisa berpindah ke benda lain.

Program menggunakan pasangan citra kiri dan kanan yang sudah dikoreksi dengan kalibrasi stereo untuk memperkirakan posisi **X, Y, Z**. Jarak di layar adalah **kedalaman Z**. Pada sistem dengan aktuator, Jetson menggunakan posisi objek **dalam piksel**, bukan XYZ, untuk menentukan perintah pan dan tilt. Python mengirim perintah melalui **pyFirmata**, yang memakai **pySerial** untuk komunikasi USB dengan **StandardFirmata** pada Arduino Uno. Pemrosesan gambar tetap dilakukan di Jetson.

## Cara menggunakan aplikasi

### 1. Siapkan perangkat dan pustaka

Untuk demonstrasi kamera, gunakan Jetson Nano dengan JetPack, dua kamera CSI, dan desktop yang dapat menampilkan jendela OpenCV. Contoh perintah mengasumsikan salinan repositori bernama `UAS_Jetson_Nano_Kel_2`. Buka terminal dari folder induknya:

```bash
cd UAS_Jetson_Nano_Kel_2
```

| Perangkat lunak | Fungsi |
| --- | --- |
| Python 3.6.9+ | Menjalankan aplikasi dan skrip ringkasan hasil. |
| OpenCV (`cv2`) dengan dukungan GStreamer pada JetPack | Membaca kamera, mendeteksi warna HSV, memproses citra stereo, dan menampilkan pratinjau. CUDA opsional untuk koreksi citra. |
| NumPy (`numpy`) | Mengolah matriks citra dan membaca parameter kalibrasi `.npz`. |
| pyFirmata 1.1.0 dan pySerial (`serial`) | Komunikasi dengan Uno. StandardFirmata adalah firmware di Uno, bukan pustaka Python. |

Gunakan OpenCV dan NumPy yang sesuai dengan JetPack. Periksa apakah keduanya bisa diimpor; untuk instalasi yang juga memakai Uno, pasang pustaka komunikasinya:

```bash
python3 -c "import cv2, numpy; print(cv2.__version__, numpy.__version__)"
python3 -m pip install "pyFirmata==1.1.0" pyserial
```

### 2. Siapkan kamera dan jalankan demonstrasi tanpa aktuator

1. Hubungkan kedua kamera. Pengaturan bawaan di [`src/config.py`](src/config.py) menggunakan kamera kiri ID `0`, kamera kanan ID `1`, dan resolusi `1280 × 720`.
2. Pastikan [`calibration/stereo_calibration.npz`](calibration/stereo_calibration.npz) sesuai dengan pasangan kamera, urutan kiri–kanan, resolusi, dan posisi pemasangan saat ini.
3. Putuskan daya laser. Di `src/config.py`, atur `ENABLE_SERVO = False` dan `ENABLE_LASER = False`. Dengan kedua nilai ini, aplikasi menjalankan deteksi, stereo, dan pencatatan CSV tanpa membuka koneksi Arduino.
4. Dari direktori `UAS_Jetson_Nano_Kel_2`, jalankan:

   ```bash
   python3 -m src.main
   ```

> [!WARNING]
> Pada konfigurasi bawaan proyek, laser diperintahkan menyala saat aplikasi terhubung ke Uno, bahkan sebelum objek dipilih. Status di layar menunjukkan perintah perangkat lunak, bukan pembacaan kondisi fisik.

### 3. Pilih objek, baca jarak, dan simpan hasil

| Tindakan | Hasil yang dapat diamati |
| --- | --- |
| Letakkan benda berwarna dalam pandangan kedua kamera, lalu klik kiri pada benda di pratinjau. | Program mulai mengikuti warna yang dipilih. Kotak deteksi bisa muncul sebelum pengukuran jarak selesai. |
| Tahan benda tetap di tempatnya. | Ketika hasil stereo valid, layar menampilkan XYZ dalam meter dan Z dalam sentimeter. Rentang Z yang diterima secara bawaan adalah 30–100 cm. `N/A` berarti belum ada hasil yang bisa dipakai, misalnya karena hasil sudah terlalu lama atau objek berpindah. |
| Fokuskan jendela kamera dan tekan **S**, atau klik **SIMPAN CSV** saat objek terdeteksi. | Satu rekaman ditambahkan ke `UAS_Jetson_Nano_Kel_2/output/hasil_pengujian.csv`. Periksa pesan `CSV:` pada pratinjau. Jika kedalaman tidak valid, kolom XYZ dibiarkan kosong. |
| Tekan **R** atau klik kanan. | Pilihan dihapus. Klik benda lain untuk memulai pengamatan berikutnya. |
| Tekan **Q** di jendela kamera. | Aplikasi keluar dan menutup pratinjau. |

Untuk membandingkan hasil dengan pengukuran manual, isi `jarak_aktual_z_cm` pada baris yang sesuai dan catat `error_z_cm` sebagai selisih absolut antara Z stereo dan Z aktual. Dari direktori repositori, jalankan `python3 -m scripts.ringkasan_pengujian` untuk membaca ringkasan CSV terbaru.

## Dokumentasi foto dan video

**[Tonton video hasil pengujian di Google Drive](https://drive.google.com/file/d/1vAyU_-hXZ0CVG1jarEPOMIT5hWYWZ1PU/view?usp=sharing)**

### Diagram arsitektur dan skema

| Diagram arsitektur sistem | Skema sambungan antarkomponen |
| --- | --- |
| ![Diagram arsitektur sistem pan-tilt kamera](docs/gambar/Arsitektur_Diagram.jpg) | ![Skema sambungan antarkomponen](docs/gambar/Skema_Wiring.jpeg) |

### Konfigurasi mekanik dan rangkaian elektronik

| Konfigurasi laser dan dua servo | Diagram rangkaian elektronik |
| --- | --- |
| ![Konfigurasi mekanik laser dan dua servo](docs/gambar/Konfigurasi_Laser_Servo.jpg) | ![Diagram rangkaian elektronik](docs/gambar/Rangkaian_Elektronik.jpg) |

### Foto rangkaian

| Foto rangkaian 1 dan 2 | Foto rangkaian 3 dan 4 |
| --- | --- |
| ![Rangkaian komponen, foto 1](docs/gambar/Wiring_Komponen.jpg) | ![Rangkaian komponen, foto 3](docs/gambar/Wiring_Komponen_3.jpg) |
| ![Rangkaian komponen, foto 2](docs/gambar/Wiring_Komponen_2.jpg) | ![Rangkaian komponen, foto 4](docs/gambar/Wiring_Komponen_4.jpg) |

### Foto pengujian

| Deteksi objek | Penghitungan jarak |
| --- | --- |
| ![Pengujian deteksi, foto 1](docs/gambar/Pengujian_Deteksi_Laser.jpg) | ![Pengujian jarak, foto 1](docs/gambar/Pengujian_Penghitungan_Jarak.jpg) |
| ![Pengujian deteksi, foto 2](docs/gambar/Pengujian_Deteksi_Laser_2.jpg) | ![Pengujian jarak, foto 2](docs/gambar/Pengujian_Penghitungan_Jarak_2.jpg) |
| ![Percobaan penghitungan jarak](docs/gambar/Pengujian_Penghitungan_Jarak_Percobaan.jpg) | ![Simpan data pengujian ke CSV](docs/gambar/Simpan_Data_Pengujian.jpg) |

## Kekurangan proyek terhadap soal UAS

- ❌ **Kondisi aman:** ketika objek hilang, perintah gerak baru berhenti, tetapi pointer tetap diperintahkan menyala pada konfigurasi bawaan. Ketika objek terlihat tetapi kedalaman tidak valid, servo masih dapat bergerak mengikuti posisi 2D.
- ❌ **Kendali 3D dan operasi otomatis:** XYZ belum digunakan untuk menentukan sudut pan–tilt dengan memperhitungkan posisi relatif kamera dan pointer. Pemilihan warna awal masih memerlukan klik pengguna.
- ⚠️ **Cakupan uji:** CSV hanya berisi target hijau. Belum ada bukti lengkap untuk tiga target pada tiga jarak, tiga posisi horizontal, dua ketinggian, dan lima ulangan per kombinasi terpilih. Hasil perbandingan monocular–stereo terkalibrasi juga belum tersedia.
- 📄 **Kelengkapan laporan:** tabel kontribusi anggota belum ditemukan dalam dokumentasi yang diperiksa; diagram arsitektur, konfigurasi mekanik berlabel, dan diagram rangkaian elektronik sudah ditambahkan. Lihat [evaluasi per persyaratan UAS](EVALUASI_UAS.md).

## Hasil pengujian dari CSV

Berikut kelima rekaman tanggal **10 Desember 2026** dari [`UAS_Jetson_Nano_Kel_2/output/hasil_pengujian.csv`](output/hasil_pengujian.csv). Semua berlabel `GREEN`, dengan status target `terdeteksi` dan status kedalaman `valid`. Nilai pada tabel dibulatkan; file CSV menyimpan presisi asli dan seluruh kolom.

| Waktu lokal | X (m) | Y (m) | Z (m) | Z stereo (cm) | Umur sampel (s) | Perintah pan (°) | Perintah tilt (°) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15:14:43 | 0,131 | −0,023 | 0,426 | 42,65 | 0,775 | 87,88 | 97,62 |
| 15:14:51 | 0,137 | −0,049 | 0,412 | 41,24 | 1,011 | 86,02 | 102,26 |
| 15:15:30 | 0,162 | 0,004 | 0,553 | 55,31 | 0,883 | 90,05 | 87,62 |
| 15:17:12 | 0,210 | 0,039 | 0,702 | 70,16 | 2,297 | 88,33 | 79,20 |
| 15:17:17 | 0,209 | 0,046 | 0,682 | 68,20 | 1,205 | 88,39 | 80,61 |

> [!NOTE]
> Z stereo adalah estimasi kamera, sudut pan–tilt adalah perintah, dan umur sampel bukan waktu respons servo. Kolom jarak aktual, *pointing error*, kena/tidak kena, dan waktu respons masih kosong. Karena itu, akurasi jarak dan kriteria keberhasilan pointing **≥80% belum dapat dinilai** dari kelima rekaman ini.
