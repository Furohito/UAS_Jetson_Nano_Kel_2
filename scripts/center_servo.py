"""Perintahkan servo Uno ke tengah tanpa kamera; jalankan dari root proyek."""
from src import config
from src.communication.firmata_controller import FirmataController


def main():
    # Jangan aktifkan laser pada prosedur pemasangan horn.
    config.ENABLE_LASER = False
    if not config.ENABLE_SERVO:
        raise RuntimeError("Aktifkan ENABLE_SERVO di src/config.py.")
    print("Lepaskan daya laser dan pastikan area gerak servo kosong.")
    controller = FirmataController().initialize()
    if controller.board is None:
        raise SystemExit("Koneksi Firmata gagal; periksa port dan Arduino.")
    try:
        print("Perintah center terkirim; matikan daya servo sebelum memasang horn.")
        input("Tekan Enter untuk menutup koneksi: ")
    finally:
        controller.close()


if __name__ == "__main__":
    main()
