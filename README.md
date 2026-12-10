# Stereo vision dan pan–tilt Firmata

Jetson Nano menggunakan dua kamera untuk mendeteksi target merah, hijau atau
biru dan mengestimasi XYZ dari stereo. Sistem menunggu klik pada objek sebelum
mengikuti warna yang dipilih. Jika ada beberapa objek warna yang sama, objek
terbesar dipilih. R atau klik kanan menghapus pilihan dan menunggu klik baru.
Servo menggunakan posisi piksel target yang dipilih (mode 2D), dengan filter
ringan dan batas langkah. Pengukuran stereo tetap berjalan untuk menampilkan
jarak dan XYZ bila valid, tetapi tidak mengendalikan servo. Saat target hilang,
servo menahan posisi terakhir.

## Status dan keselamatan

**Laser diperintahkan ON secara default saat aplikasi terhubung ke Uno**, juga
saat target hilang, depth invalid, dan sebelum servo dikalibrasi. Ini pilihan
pengguna dan **tidak memenuhi syarat keselamatan pointer pada soal UAS**.
Atur `ENABLE_LASER = False` untuk pengujian tanpa laser. Saat keluar normal,
aplikasi mencoba mengirim OFF, tetapi StandardFirmata tidak menjamin OFF saat
USB terputus, aplikasi hang atau Arduino reset. Sediakan pemutus daya manual;
watchdog hardware independen tetap direkomendasikan. Gunakan laser Class 1/2,
jangan arahkan ke mata atau permukaan reflektif, dan uji awal dengan LED.
Status laser pada layar menunjukkan perintah, bukan pembacaan fisik.

Tracking bergantung pada kualitas stereo dan identifikasi warna, bukan jaminan
identitas objek. Dua objek dengan warna sama dapat tertukar. Mode 2D adalah
perkiraan tanpa jarak atau offset kamera-pointer: titik laser dapat meleset dan
gerakan saat depth tidak valid tidak memenuhi kondisi aman soal UAS. Sudut 2D
berasal dari pemetaan gambar ke servo, bukan umpan balik posisi laser. Target
hilang menghentikan perintah gerak baru.
Servo menahan posisi, bukan dilepas dari daya.
Tidak ada umpan balik posisi atau jaminan berhenti pada kerusakan hardware.

## Wiring dan persiapan

* Jetson USB ke Arduino Uno dengan StandardFirmata (57600 baud); default
  `/dev/ttyUSB0`, ubah `ARDUINO_SERIAL_PORT` di `src/config.py` bila perlu.
* Sinyal pan ke Uno D9 dan tilt ke D10. D7 adalah kontrol laser aktif-HIGH.
  Pengguna harus memverifikasi fungsi pin S, tegangan dan arus modul KY-008
  sebelum menghubungkannya; beberapa varian berbeda dan pin Uno memiliki batas arus.
* Suplai 5 V servo terpisah dengan kapasitas cukup; satukan GND suplai servo dan
  Arduino. Jangan menyalakan dua servo dari pin 5 V Uno. Verifikasi spesifikasi
  board, polaritas dan rangkaian sebelum menyalakan.
  Jetson pin fisik 2 = 5 V dan 6 = GND, tetapi adaptor 5 V 4 A tidak
  membuktikan header dapat memasok dua servo; ukur arus/tegangan dan verifikasi
  batas board sebelum mempertimbangkan pemakaian header untuk servo.
* Upload contoh **StandardFirmata** lewat Arduino IDE, lalu tutup Serial Monitor.
  Lihat `arduino/README.md` untuk petunjuk.

## Instalasi dan konfigurasi

Gunakan Python 3.6+ dan OpenCV/NumPy yang kompatibel dengan JetPack. Pada
Jetson, instal pyFirmata yang kompatibel, misalnya:

```bash
python3 -m pip install "pyFirmata==1.1.0"
python3 -m src.main
```

## Center servo dan pemasangan horn

Pada koneksi awal, program memerintahkan kedua servo ke sudut tengah (default
90°), menunggu 1,5 detik, lalu mulai tracking. Saat keluar normal dengan Q
atau Ctrl+C, program mencoba mematikan laser, memerintahkan kembali ke tengah,
menunggu, lalu menutup koneksi. Atur waktu dengan `SERVO_CENTER_WAIT_S`.
Gerakan ke tengah dapat terjadi cepat; pastikan area mekanik kosong.

Untuk center tanpa kamera, putuskan daya laser lalu jalankan:

```bash
python3 -m scripts.center_servo
```

Tunggu gerak berhenti, **matikan daya servo**, lalu pasang horn pada orientasi
tengah mekanik. Enter menutup skrip. Skrip memerintahkan laser OFF, namun ini
tidak menggantikan pemutusan daya laser fisik. SG90 tidak memberikan umpan
balik posisi: perintah dan waktu tunggu tidak membuktikan center tercapai.
Jika daya/USB terputus, proses crash, servo macet atau perintah gagal,
servo tidak dijamin bisa kembali ke tengah. Jangan mengandalkan ini sebagai
mekanisme keselamatan.

Pengaturan awal `POINTER_CALIBRATED = True` memungkinkan tracking 2D dicoba,
bukan berarti pointer sudah dikalibrasi. Kamera dan servo terpisah, sehingga
pemetaan 2D dapat meleset. `POINTER_OFFSET_M` tidak digunakan untuk tracking 2D;
kalibrasi offset saja tidak menjamin laser tepat pada target. Periksa arah,
sudut tengah dan batas servo dengan laser
terputus. Gerakan pertama dapat menuju posisi tengah yang diasumsikan; mulai
tanpa beban dan awasi area gerak. Jika gerak tidak aman, hentikan aplikasi.
Rentang perkiraan 2D diatur dengan `FALLBACK_2D_HALF_PAN_DEG` dan
`FALLBACK_2D_HALF_TILT_DEG`. Arah memakai `SERVO_PAN_DIRECTION` dan
`SERVO_TILT_DIRECTION`; pan diset -1 sesuai laporan arah terbalik.
`TARGET_SMOOTHING_ALPHA`, `SERVO_SPEED_DEG_PER_S`, `FIRMATA_MAX_STEP_DEG`
dan `ARDUINO_TRACK_INTERVAL_S` mengatur kehalusan dan kecepatan. Langkah
perintah dihitung dari waktu sebenarnya dan dibatasi setelah jeda; ini bukan
umpan balik atau jaminan kecepatan fisik konstan. Lakukan
penyesuaian bertahap tanpa laser.

## Performa Jetson dan CUDA

Deteksi warna memproses hanya warna terpilih sekali per frame pada setengah
ukuran; kotak dikembalikan ke koordinat asli sebelum pengukuran stereo. Objek
sangat kecil dapat lebih sulit dideteksi. Depth tetap
berjalan di worker dan dijadwalkan paling cepat setiap 1 detik untuk mengurangi
beban; hasil jarak dapat lebih lambat dari tracking. Kamera kanan hanya
di-rectify ketika ada pengukuran depth yang dijadwalkan, menggunakan pasangan
kiri–kanan dari pembacaan kamera yang sama. Resolusi stereo tidak
diubah karena harus sesuai dengan file kalibrasi. FPS di layar perlu diukur
pada perangkat; tidak ada jaminan FPS atau kecepatan mekanis tertentu. Setiap
lima detik log `[PERF]` menunjukkan waktu rata-rata penarikan pasangan kamera,
rectification kiri (termasuk grayscale), rectification kanan (rata-rata atas
semua frame), deteksi dan tampilan dalam ms/frame.
Pekerjaan depth berjalan di worker terpisah dan tidak dihitung dalam waktu
deteksi; tetap dapat membebani CPU. FPS `cam` yang ditampilkan adalah pasangan
yang diproses per detik, bukan pengukuran FPS mentah sensor.

Program mencoba CUDA untuk **rectification** jika OpenCV mendeteksi perangkat
dan memiliki binding `cv2.cuda.remap`; jika tidak, otomatis memakai CPU. Deteksi
HSV, SGBM dan kontrol servo masih menggunakan CPU. Log saat mulai menunjukkan
backend yang dipakai; GPU tidak otomatis lebih cepat karena transfer gambar.
Periksa Jetson dengan:

```bash
python3 -c "import cv2; print(cv2.__version__); print(cv2.cuda.getCudaEnabledDeviceCount()); print(hasattr(cv2.cuda, 'remap'))"
tegrastats
```

Pada OpenCV sistem Jetson ini, CPU fallback dapat dipakai tanpa build CUDA.
Pantau suhu dan daya Jetson; mode performa memerlukan pendinginan dan suplai
memadai.

## Verifikasi UAS

### Mencatat hasil pengujian dengan tombol S

1. Jalankan `python3 -m src.main`, klik objek target sampai warna terdeteksi.
2. Fokuskan jendela kamera dan tekan **S**, atau klik **SIMPAN CSV**. Satu
   snapshot langsung ditambahkan ke `output/hasil_pengujian.csv`, tanpa input
   terminal. Baris `CSV:` di preview menunjukkan berhasil atau gagal.
   Simpan hanya ketika target terdeteksi; jika depth belum valid, kolom XYZ
   kosong dan status depth dicatat tidak valid.
3. Jarak aktual Z, posisi, pointing error, kena target dan data manual lainnya
   tidak diukur otomatis. Lengkapi pada CSV untuk analisis; jika mengedit CSV,
   hitung juga `error_z_cm` sebagai selisih absolut Z stereo dan Z aktual.
4. Buat ringkasan dan penilaian kriteria dari CSV yang sama:

   ```bash
   python3 -m scripts.ringkasan_pengujian
   ```

   Keluaran skrip mencakup ringkasan per target, baris `KRITERIA`
   (jumlah target berbeda minimal 3 dan success rate minimal 80%, masing-
   masing ditandai `LULUS`/`BELUM`), serta `ANALISIS PER JARAK AKTUAL Z`
   yang mengelompokkan rata-rata error depth dan pointing error per jarak.
   Data kosong tidak pernah ditandai lulus.

Jalankan `python3 -m unittest discover -s tests -p "test_*.py" -v`. Test
software tidak menggantikan pengujian Jetson, servo, stereo dan rangkaian.
Ukur error jarak, pointing error, waktu respons dan success rate pada minimal
tiga jarak, tiga posisi horizontal dan dua ketinggian; lakukan minimal lima
percobaan setiap kombinasi terpilih. Uji target berpindah dan hilang. Soal juga
meminta perbandingan monocular–stereo yang dikalibrasi, dokumentasi mekanik,
hasil dan video; metode monocular dan hasil pengujian tersebut belum tersedia.
Tidak ada klaim bahwa target 80% telah tercapai.
Rincian persyaratan yang belum dipatuhi dan yang belum terverifikasi ada di
`docs/STATUS_UAS.md`.

`docs/ARDUINO_INTEGRATION.md` berisi petunjuk integrasi Firmata dan wiring.
