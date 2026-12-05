
"""
Konfigurasi utama UAS AI for Robotics.
Target kompatibilitas: Python 3.6.9+
"""

from pathlib import Path


# ============================================================
# PATH PROYEK DAN KALIBRASI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CALIBRATION_FILE = (
    PROJECT_ROOT / "calibration" / "stereo_calibration.npz"
)


# ============================================================
# KONFIGURASI RESOLUSI KAMERA
# ============================================================

IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
IMAGE_SIZE = (IMAGE_WIDTH, IMAGE_HEIGHT)


# ============================================================
# KONFIGURASI STEREO CAMERA - JETSON NANO
# ============================================================

CAMERA_LEFT_ID = 0
CAMERA_RIGHT_ID = 1

CAMERA_FPS = 30
CAMERA_FLIP_METHOD = 2


# ============================================================
# KONFIGURASI COMPUTER VISION
# ============================================================

MIN_CONTOUR_AREA = 500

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


# ============================================================
# BATAS PENGUKURAN JARAK
# ============================================================

MIN_DEPTH_M = 0.30
MAX_DEPTH_M = 1.00


# ============================================================
# KONFIGURASI AKTUATOR
# ============================================================

# Tetap False selama pengujian kamera dan computer vision.
ENABLE_SERVO = False
ENABLE_LASER = False
