
"""
============================================================
MAIN PROGRAM - UAS AI FOR ROBOTICS
============================================================

Deskripsi:
    Program utama untuk mengintegrasikan sistem Stereo Vision,
    Color Detection, Depth Estimation, Servo Pan-Tilt, dan Laser.

Fitur:
    1. Mengambil gambar dari dua kamera IMX219.
    2. Melakukan stereo rectification.
    3. Mendeteksi tiga warna target: RED, GREEN, dan BLUE.
    4. Mengestimasi koordinat XYZ menggunakan Stereo Vision.
    5. Mengubah koordinat XYZ menjadi sudut pan dan tilt.
    6. Menggerakkan dua servo SG90.
    7. Mengaktifkan laser jika target memiliki koordinat valid.
    8. Menampilkan hasil deteksi dan FPS secara real-time.

WIRING JETSON NANO (BOARD):
    Kamera:
        Left  -> CSI Camera 0
        Right -> CSI Camera 1

    Servo Pan (SG90):
        Signal -> Pin 33
        VCC    -> External 5V
        GND    -> GND Jetson

    Servo Tilt (SG90):
        Signal -> Pin 32
        VCC    -> External 5V
        GND    -> GND Jetson

    Laser Module:
        IN     -> Pin 15
        VCC    -> External supply sesuai spesifikasi
        GND    -> GND bersama

Catatan:
    - Servo dan laser dikendalikan melalui Jetson.GPIO.
    - Gunakan driver transistor/MOSFET yang sesuai untuk laser.
    - Jangan menghubungkan servo atau laser langsung ke GPIO
      untuk mengambil daya.
    - Laser tidak boleh diarahkan ke mata manusia atau hewan.
    - ENABLE_SERVO dan ENABLE_LASER di config.py secara
      default harus False sebelum pengujian perangkat keras.

============================================================
"""

import cv2
import time
import math

from src.config import ENABLE_SERVO, ENABLE_LASER

from src.vision.stereo_camera import StereoCamera
from src.vision.detect_color import ColorDetector
from src.vision.measure_depth import StereoDepthEstimator

from src.laser.coordinate_mapping import CoordinateMapper
from src.laser.servo_control import ServoController
from src.laser.laser_control import LaserController


# ==========================================================
# SYSTEM CONFIGURATION
# ==========================================================

WINDOW_NAME = "UAS AI FOR ROBOTICS"

# Aktuator laser membutuhkan servo untuk mengarahkan target.
if ENABLE_LASER and not ENABLE_SERVO:
    raise RuntimeError(
        "ENABLE_SERVO harus True jika ENABLE_LASER diaktifkan."
    )


# ==========================================================
# TARGET VALIDATION
# ==========================================================

def validate_xyz(xyz):
    """
    Memastikan koordinat XYZ valid sebelum digunakan.

    Koordinat harus:
        - Tidak None.
        - Memiliki X, Y, Z.
        - Memiliki nilai numerik dan finite.
        - Memiliki Z positif.
    """

    if xyz is None:
        return False

    try:
        x = float(xyz["X"])
        y = float(xyz["Y"])
        z = float(xyz["Z"])

        return (
            math.isfinite(x)
            and math.isfinite(y)
            and math.isfinite(z)
            and z > 0
        )

    except (KeyError, TypeError, ValueError):
        return False


# ==========================================================
# DRAW DETECTION
# ==========================================================

def draw_detections(frame, detections, selected_target=None):
    """Menggambar bounding box dan informasi target."""

    output = frame.copy()

    for detection in detections:
        x, y, w, h = detection["bbox"]
        color_name = detection["color"]

        color_map = {
            "RED": (0, 0, 255),
            "GREEN": (0, 255, 0),
            "BLUE": (255, 0, 0)
        }

        color = color_map.get(color_name, (255, 255, 255))

        cv2.rectangle(
            output,
            (x, y),
            (x + w, y + h),
            color,
            2
        )

        cv2.putText(
            output,
            color_name,
            (x, max(y - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    if selected_target is not None:
        x, y, w, h = selected_target["bbox"]
        xyz = selected_target["xyz"]

        cv2.putText(
            output,
            "X:{:.2f} Y:{:.2f} Z:{:.2f}m".format(
                xyz["X"], xyz["Y"], xyz["Z"]
            ),
            (x, min(y + h + 25, output.shape[0] - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            2
        )

    return output


# ==========================================================
# TARGET PROCESSING
# ==========================================================

def process_stereo_pair(
    left_frame,
    right_frame,
    detector,
    depth_estimator,
    coordinate_mapper
):
    """
    Memproses satu pasang gambar stereo.

    Return:
        left_output  : Gambar dengan informasi deteksi.
        right_rect   : Gambar kanan hasil rectification.
        target       : Target valid dengan XYZ dan sudut servo.
        detections   : Semua hasil deteksi warna.
    """

    # 1. Stereo rectification dan depth estimation.
    depth_result = depth_estimator.compute(
        left_frame,
        right_frame
    )

    left_rect = depth_result["left_rectified"]
    right_rect = depth_result["right_rectified"]

    # 2. Color detection pada gambar kiri yang sudah rectified.
    detections = detector.detect(left_rect)

    valid_targets = []

    # 3. Mengestimasi XYZ untuk setiap bounding box.
    for detection in detections:

        bbox = detection["bbox"]

        xyz = depth_estimator.estimate_region(
            depth_result,
            bbox
        )

        if not validate_xyz(xyz):
            continue

        # 4. Mengubah XYZ menjadi sudut servo.
        angles = coordinate_mapper.map_xyz(
            xyz["X"],
            xyz["Y"],
            xyz["Z"]
        )

        valid_targets.append({
            "color": detection["color"],
            "bbox": bbox,
            "xyz": xyz,
            "angles": angles,
            "area": detection["area"]
        })

    # 5. Memilih target valid dengan area terbesar.
    selected_target = None

    if valid_targets:
        selected_target = max(
            valid_targets,
            key=lambda item: item["area"]
        )

    left_output = draw_detections(
        left_rect,
        detections,
        selected_target
    )

    return (
        left_output,
        right_rect,
        selected_target,
        detections
    )


# ==========================================================
# MAIN APPLICATION
# ==========================================================

def main():

    print("=" * 55)
    print(" UAS AI FOR ROBOTICS - STEREO VISION SYSTEM")
    print("=" * 55)

    print("[CONFIG] Servo enabled :", ENABLE_SERVO)
    print("[CONFIG] Laser enabled :", ENABLE_LASER)

    camera = StereoCamera()
    detector = ColorDetector()
    depth_estimator = StereoDepthEstimator()
    coordinate_mapper = CoordinateMapper()

    servo = None
    laser = None

    camera_opened = False
    servo_initialized = False
    laser_initialized = False

    previous_time = time.time()

    try:

        # --------------------------------------------------
        # INITIALIZE CAMERA
        # --------------------------------------------------

        print("[SYSTEM] Initializing stereo camera...")

        if not camera.open():
            raise RuntimeError("Gagal membuka stereo camera.")

        camera_opened = True

        print("[SYSTEM] Stereo camera ready.")

        # --------------------------------------------------
        # INITIALIZE SERVO
        # --------------------------------------------------

        if ENABLE_SERVO:

            print("[SYSTEM] Initializing servo...")

            servo = ServoController(
                pan_pin=33,
                tilt_pin=32
            )

            servo.initialize()
            servo_initialized = True

            servo.center()

            print("[SYSTEM] Servo ready.")

        # --------------------------------------------------
        # INITIALIZE LASER
        # --------------------------------------------------

        if ENABLE_LASER:

            print("[SYSTEM] Initializing laser...")

            laser = LaserController(
                laser_pin=15,
                active_high=True
            )

            laser.initialize()
            laser_initialized = True
            laser.laser_off()

            print("[SYSTEM] Laser ready.")

        print("[SYSTEM] Starting main loop...")
        print("[SYSTEM] Press Q to exit.")

        # --------------------------------------------------
        # MAIN LOOP
        # --------------------------------------------------

        while True:

            # Ambil frame kiri dan kanan.
            frames = camera.read()

            if frames is None:
                print("[WARNING] Camera frame unavailable.")
                if laser_initialized:
                    laser.laser_off()
                continue

            left_frame, right_frame = frames

            if left_frame is None or right_frame is None:
                if laser_initialized:
                    laser.laser_off()
                continue

            # Proses vision.
            (
                left_output,
                right_rect,
                target,
                detections
            ) = process_stereo_pair(
                left_frame,
                right_frame,
                detector,
                depth_estimator,
                coordinate_mapper
            )

            # --------------------------------------------------
            # SERVO AND LASER CONTROL
            # --------------------------------------------------

            if target is not None:

                xyz = target["xyz"]
                angles = target["angles"]

                print(
                    "[TARGET] {} | XYZ: ({:.3f}, {:.3f}, {:.3f}) m"
                    .format(
                        target["color"],
                        xyz["X"],
                        xyz["Y"],
                        xyz["Z"]
                    )
                )

                print(
                    "[SERVO] Pan: {:.2f} | Tilt: {:.2f}"
                    .format(
                        angles["pan"],
                        angles["tilt"]
                    )
                )

                # Gerakkan servo jika diaktifkan.
                if servo_initialized:

                    servo.move(
                        angles["pan"],
                        angles["tilt"]
                    )

                # Aktifkan laser hanya jika servo dan target valid.
                if laser_initialized and servo_initialized:

                    laser.laser_on(target_valid=True)

            else:

                # Tidak ada target valid.
                if laser_initialized:
                    laser.laser_off()

            # --------------------------------------------------
            # FPS CALCULATION
            # --------------------------------------------------

            current_time = time.time()

            elapsed = current_time - previous_time
            fps = 1.0 / elapsed if elapsed > 0 else 0.0

            previous_time = current_time

            cv2.putText(
                left_output,
                "FPS: {:.2f}".format(fps),
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

            status = (
                "TARGET VALID"
                if target is not None
                else "NO VALID TARGET"
            )

            cv2.putText(
                left_output,
                status,
                (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0) if target else (0, 0, 255),
                2
            )

            # --------------------------------------------------
            # DISPLAY
            # --------------------------------------------------

            cv2.imshow("LEFT - DETECTION", left_output)
            cv2.imshow("RIGHT - RECTIFIED", right_rect)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

    except KeyboardInterrupt:

        print("\n[SYSTEM] Interrupted by user.")

    except Exception as error:

        print("[ERROR] {}".format(error))

    finally:

        # --------------------------------------------------
        # SAFE SHUTDOWN
        # --------------------------------------------------

        print("[SYSTEM] Shutting down...")

        if laser_initialized:
            laser.close()

        if servo_initialized:
            servo.center()
            servo.close()

        if camera_opened:
            camera.release()

        cv2.destroyAllWindows()

        print("[SYSTEM] Shutdown complete.")


if __name__ == "__main__":
    main()
