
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
DISPLAY_WIDTH_PER_CAMERA = 960
FPS_INTERVAL_S = 1.0
PERF_LOG_INTERVAL_S = 5.0
# Ukuran deteksi HSV saja; frame stereo dan kalibrasi tetap resolusi asli.
TRACKING_SCALE = 0.5
DEPTH_INTERVAL_S = 1.0
DEPTH_MAX_AGE_S = 2.5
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

ENABLE_SERVO = True
ENABLE_LASER = True
# KY-008 diasumsikan aktif-HIGH, diverifikasi pengguna. Laser tetap menyala
# saat aplikasi terhubung, termasuk ketika target/depth tidak valid.
ARDUINO_SERIAL_PORT = "/dev/ttyUSB0"
ARDUINO_BAUDRATE = 115200
ARDUINO_TRACK_INTERVAL_S = 0.03

# StandardFirmata menggunakan 57600 baud dan nomor pin Arduino, bukan pin Jetson.
FIRMATA_BAUDRATE = 57600
FIRMATA_PAN_PIN = 9
FIRMATA_TILT_PIN = 10
FIRMATA_LASER_PIN = 7
# Posisi pusat rotasi pointer relatif terhadap kamera kiri rectified (meter).
# Default perkiraan tanpa kalibrasi: tidak menjamin pointer mengenai target.
POINTER_OFFSET_M = (0.0, 0.0, 0.0)
POINTER_CALIBRATED = True
POINTER_PAN_CENTER = 90.0
POINTER_TILT_CENTER = 90.0
# Waktu tunggu setelah perintah center, bukan pembacaan posisi servo.
SERVO_CENTER_WAIT_S = 1.5
FIRMATA_MAX_STEP_DEG = 8.0
SERVO_SPEED_DEG_PER_S = 160.0
# Batasi langkah setelah frame terlambat agar servo tidak meloncat mendadak.
SERVO_MAX_ELAPSED_S = 0.1
TARGET_SMOOTHING_ALPHA = 0.7
# Perkiraan sudut dari tengah ke tepi gambar; perlu disesuaikan dengan mekanik.
FALLBACK_2D_HALF_PAN_DEG = 45.0
FALLBACK_2D_HALF_TILT_DEG = 45.0
TARGET_MAX_DISPLACEMENT_PX = 60

# Pin fisik BOARD. Balik arah menjadi -1 jika gerakan menjauhi objek.
SERVO_PAN_PIN = 32
SERVO_TILT_PIN = 33
SERVO_PAN_DIRECTION = -1
SERVO_TILT_DIRECTION = 1
SERVO_MIN_ANGLE = 45.0
SERVO_MAX_ANGLE = 135.0
SERVO_DEADBAND = 0.08
SERVO_STEP_DEGREES = 2.0
SERVO_INTERVAL_S = 0.1
