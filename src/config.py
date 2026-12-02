
"""
Konfigurasi utama UAS AI for Robotics.
Target kompatibilitas: Python 3.6.9+
"""

from pathlib import Path

# Root folder proyek UAS_AI_ROBOTICS
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Lokasi file hasil kalibrasi stereo versi (3)
CALIBRATION_FILE = (
    PROJECT_ROOT / "calibration" / "stereo_calibration.npz"
)

# Resolusi sesuai hasil kalibrasi versi (3)
IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
IMAGE_SIZE = (IMAGE_WIDTH, IMAGE_HEIGHT)

# Konfigurasi kamera Jetson Nano
CAMERA_LEFT_ID = 0
CAMERA_RIGHT_ID = 1
CAMERA_FPS = 30
CAMERA_FLIP_METHOD = 2

# Pengaturan deteksi objek
MIN_CONTOUR_AREA = 500

# Rentang HSV awal untuk tiga target warna
# Nilai dapat disesuaikan berdasarkan pencahayaan.
HSV_RANGES = {
    "RED": [
        ((0, 100, 70), (10, 255, 255)),
        ((170, 100, 70), (180, 255, 255))
    ],

    "GREEN": [
        ((35, 70, 50), (85, 255, 255))
    ],

    "BLUE": [
        ((90, 70, 50), (130, 255, 255))
    ]
}

# Keamanan aktuator: nonaktif selama pengembangan
ENABLE_SERVO = False
ENABLE_LASER = False
