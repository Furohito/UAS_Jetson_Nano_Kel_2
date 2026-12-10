# Arduino Uno dan StandardFirmata

Integrasi ini belum diuji pada perangkat fisik. Program `src.main` memakai
StandardFirmata, bukan perintah serial `TRACK` dari firmware lama.

## Upload firmware

1. Hubungkan Uno ke komputer melalui USB data.
2. Di Arduino IDE, buka **File → Examples → Firmata → StandardFirmata**.
   Bila tidak tersedia, instal library Firmata lewat Library Manager.
3. Pilih board **Arduino Uno** dan port yang benar, lalu klik Upload.
4. Tutup Serial Monitor, sambungkan Uno ke Jetson melalui USB.

Tidak perlu mengedit pin dalam StandardFirmata; program Python mengaturnya.
Periksa port dengan `ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null`. Port default
proyek `/dev/ttyUSB0`, dan baud StandardFirmata 57600.

## Wiring dan daya

| Sinyal | Uno |
|---|---|
| Servo pan | D9 |
| Servo tilt | D10 |
| Laser KY-008 | D7, diasumsikan aktif-HIGH |

Hubungkan ground servo dan Uno. Gunakan suplai 5 V servo yang telah dibuktikan
mampu memasok arus start/stall; jangan mengambil daya dua servo dari pin 5 V
Uno. Jetson pin fisik 2 adalah 5 V dan pin 6 adalah ground, tetapi adaptor
5 V 4 A tidak membuktikan kemampuan header. Periksa batas board dan ukur arus
serta tegangan; suplai servo terpisah lebih disarankan.

Pastikan fungsi S, VCC dan GND KY-008, polaritas, rating arus serta kesesuaian
pin Uno melalui dokumentasi dan pengukuran sebelum menyambung. Modul berbeda
bisa memiliki rangkaian berbeda. Jangan arahkan laser ke mata atau permukaan
reflektif; gunakan Class 1/2 dan uji awal dengan laser terputus.

## Jalankan

```bash
python3 -m pip install "pyFirmata==1.1.0"
python3 -m src.main
```

Ubah `ARDUINO_SERIAL_PORT` di `src/config.py` bila port berbeda; jika akses
ditolak, periksa izin port dan grup `dialout`. Pengaturan awal memakai offset
pointer nol sebagai perkiraan sehingga gerakan bisa meleset. Uji satu servo
tanpa beban terlebih dahulu; arah dapat dibalik dengan
`SERVO_PAN_DIRECTION`/`SERVO_TILT_DIRECTION`.

Klik target merah, hijau atau biru untuk mulai tracking. Sebelum klik, dan
setelah tombol R atau klik kanan, sistem menunggu pilihan dan tidak mengirim
perintah gerak baru. Jika beberapa objek berwarna sama, yang terbesar dipilih.
Servo selalu menggunakan perkiraan arah 2D dari posisi gambar. Stereo masih
mengukur depth dan XYZ, tetapi tidak mengendalikan servo. Gerakan saat depth
tidak valid tidak memenuhi syarat UAS dan tidak menjamin laser mengenai target.

`ENABLE_LASER = True` memerintahkan laser menyala selama aplikasi terhubung,
termasuk saat target hilang atau depth tidak valid. Ini tidak memenuhi kondisi
aman soal UAS. Untuk uji awal atur ke `False`. Saat keluar normal aplikasi
mencoba mematikan D7, tetapi Firmata tidak menjamin mati saat host macet atau
USB terputus. Gunakan pemutus daya manual dan pertimbangkan watchdog hardware
independen; status pada layar tidak mengukur keadaan fisik laser.
