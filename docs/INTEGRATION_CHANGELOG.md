# Ringkasan integrasi (riwayat)

**Saat ini:** aplikasi memakai StandardFirmata melalui `firmata_controller.py`.
Firmware serial khusus yang disebut dalam riwayat di bawah sudah dihapus dan
tidak digunakan; timeout dan perilaku laser lama tidak berlaku untuk Firmata.

- Mempertahankan implementasi sisi HEAD pada penanda konflik yang ada di konfigurasi, kamera, depth, dua test dan skrip live; tidak mengubah file kalibrasi.
- Menambahkan controller USB serial Uno, rate limit, validasi koordinat, STOP sekali dan penutupan aman; aplikasi tetap hidup tanpa Arduino.
- Menghubungkan deteksi warna existing ke controller di main, menampilkan target warna dan mempertahankan tracking/preview stereo.
- Menambahkan firmware Uno dengan parser terbatas, servo proportional, filter, batas, timeout dan laser default OFF.
- Menambahkan pengujian mock serial serta dokumentasi. Modul GPIO lama tidak dipakai oleh aplikasi utama.
- Semua kemampuan hardware, kompilasi Uno dan batas daya masih memerlukan verifikasi pada perangkat.
