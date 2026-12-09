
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
MAX_PAIR_SKEW_MS = 25
DISPLAY_WIDTH_PER_CAMERA = 640
FPS_INTERVAL_S = 1.0
DEPTH_INTERVAL_S = 0.25
DEPTH_MAX_AGE_S = 1.5
ORB_FEATURES = 450
SELECTION_SIZE = 112
SEARCH_MARGIN = 64
MIN_MATCHES = 10
MATCH_RATIO = 0.75
SGBM_BLOCK_SIZE = 5
SGBM_OPTIONS = dict(disp12MaxDiff=1, uniquenessRatio=10,
                    speckleWindowSize=100, speckleRange=2)


# ============================================================
# KONFIGURASI COMPUTER VISION
# ============================================================

<<<<<<< HEAD
=======

# ============================================================
# KONFIGURASI COMPUTER VISION
# ============================================================

>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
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
<<<<<<< HEAD
ENABLE_SERVO = True
=======
ENABLE_SERVO = False
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
ENABLE_LASER = False

# Pin fisik BOARD. Balik arah menjadi -1 jika gerakan menjauhi objek.
SERVO_PAN_PIN = 32
SERVO_TILT_PIN = 33
SERVO_PAN_DIRECTION = 1
SERVO_TILT_DIRECTION = 1
SERVO_MIN_ANGLE = 45.0
SERVO_MAX_ANGLE = 135.0
SERVO_DEADBAND = 0.08
SERVO_STEP_DEGREES = 2.0
SERVO_INTERVAL_S = 0.1
