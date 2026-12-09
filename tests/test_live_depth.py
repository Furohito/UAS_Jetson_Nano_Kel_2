
"""
Live Stereo Depth Test - Optimized for Jetson Nano.

Input:
    Dua kamera IMX219 CSI melalui GStreamer.

Fitur:
    - Stereo rectification
    - Stereo disparity
    - Depth estimation
    - ROI selection menggunakan mouse
    - Satu window preview

Kontrol:
    Klik dan drag mouse = Pilih ROI
    C = Hapus ROI
    Q = Keluar
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np

# Tambahkan root project ke Python path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.vision.stereo_camera import StereoCamera
from src.vision.measure_depth import StereoDepthEstimator


# ============================================================
# CONFIGURATION
# ============================================================

WIDTH = 1280
HEIGHT = 720

PREVIEW_WIDTH = 640
PREVIEW_HEIGHT = 360

TARGET_FPS = 10
FRAME_INTERVAL = 1.0 / TARGET_FPS

WINDOW_NAME = "JETSON STEREO DEPTH"

selected_roi = None
drawing = False
start_point = None
end_point = None


# ============================================================
# MOUSE CALLBACK
# ============================================================

def mouse_callback(event, x, y, flags, param):

    global selected_roi
    global drawing
    global start_point
    global end_point

    if event == cv2.EVENT_LBUTTONDOWN:

        drawing = True
        start_point = (x, y)
        end_point = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing:

        end_point = (x, y)

    elif event == cv2.EVENT_LBUTTONUP and drawing:

        drawing = False
        end_point = (x, y)

        x1 = min(start_point[0], end_point[0])
        y1 = min(start_point[1], end_point[1])

        x2 = max(start_point[0], end_point[0])
        y2 = max(start_point[1], end_point[1])

        if x2 > x1 and y2 > y1:

            scale_x = WIDTH / float(PREVIEW_WIDTH)
            scale_y = HEIGHT / float(PREVIEW_HEIGHT)

            # Konversi koordinat preview ke koordinat asli.
            real_x = int(x1 * scale_x)
            real_y = int(y1 * scale_y)
            real_w = int((x2 - x1) * scale_x)
            real_h = int((y2 - y1) * scale_y)

            selected_roi = (
                real_x,
                real_y,
                real_w,
                real_h
            )

            print("\nROI dipilih:", selected_roi)


# ============================================================
# PREVIEW
# ============================================================

def create_preview(left_image, disparity, result, estimator):

    # Perkecil hanya untuk tampilan.
    left_display = cv2.resize(
        left_image,
        (PREVIEW_WIDTH, PREVIEW_HEIGHT),
        interpolation=cv2.INTER_AREA
    )

    # Visualisasi disparity.
    disparity_display = (
        estimator.create_disparity_visualization(
            disparity
        )
    )

    disparity_display = cv2.resize(
        disparity_display,
        (PREVIEW_WIDTH, PREVIEW_HEIGHT),
        interpolation=cv2.INTER_AREA
    )

    # Gambar ROI saat mouse sedang drag.
    if drawing and start_point and end_point:

        cv2.rectangle(
            left_display,
            start_point,
            end_point,
            (255, 255, 0),
            2
        )

    # Tampilkan ROI dan hasil pengukuran.
    if selected_roi is not None:

        x, y, w, h = selected_roi

        scale_x = PREVIEW_WIDTH / float(WIDTH)
        scale_y = PREVIEW_HEIGHT / float(HEIGHT)

        x1 = int(x * scale_x)
        y1 = int(y * scale_y)
        x2 = int((x + w) * scale_x)
        y2 = int((y + h) * scale_y)

        cv2.rectangle(
            left_display,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        measurement = estimator.estimate_region(
            result,
            selected_roi
        )

        if measurement is not None:

            distance_cm = measurement["Z"] * 100

            cv2.putText(
                left_display,
                "Distance: {:.2f} cm".format(distance_cm),
                (15, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.putText(
                left_display,
                "Valid pixels: {}".format(
                    measurement["valid_pixels"]
                ),
                (15, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

        else:

            cv2.putText(
                left_display,
                "Depth unavailable",
                (15, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

    # Gabungkan kamera kiri dan disparity.
    combined = np.hstack((
        left_display,
        disparity_display
    ))

    cv2.putText(
        combined,
        "LEFT CAMERA",
        (15, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.putText(
        combined,
        "DISPARITY",
        (PREVIEW_WIDTH + 15, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    return combined


# ============================================================
# MAIN
# ============================================================

def main():

    global selected_roi
    global drawing
    global start_point
    global end_point

    camera = None
    frame_count = 0

    try:

        print("\n================================")
        print("LIVE STEREO DEPTH TEST")
        print("================================")

        # 1. Load calibration.
        print("\nLoading stereo calibration...")

        estimator = StereoDepthEstimator()

        print("Calibration loaded.")

        # 2. Open IMX219 cameras.
        print("\nOpening IMX219 cameras...")

        camera = StereoCamera(
            width=WIDTH,
            height=HEIGHT,
            framerate=30,
            flip_method=2,
            left_sensor_id=0,
            right_sensor_id=1
        )

        camera.open()

        print("Left and right cameras opened.")

        # 3. Create preview window.
        cv2.namedWindow(
            WINDOW_NAME,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            WINDOW_NAME,
            PREVIEW_WIDTH * 2,
            PREVIEW_HEIGHT
        )

        cv2.setMouseCallback(
            WINDOW_NAME,
            mouse_callback
        )

        print("\n================================")
        print("CONTROLS")
        print("================================")
        print("Mouse drag : Select ROI")
        print("C          : Clear ROI")
        print("Q          : Quit")
        print("================================\n")

        # 4. Main loop.
        while True:

            loop_start = time.perf_counter()

            # Ambil frame dari dua kamera.
            left_frame, right_frame = camera.read()

            if left_frame is None or right_frame is None:
                continue

            # Validasi ukuran gambar.
            if (
                left_frame.shape[:2] != (HEIGHT, WIDTH)
                or right_frame.shape[:2] != (HEIGHT, WIDTH)
            ):

                print("Invalid camera resolution.")
                continue

            # 5. Stereo depth processing.
            result = estimator.compute(
                left_frame,
                right_frame
            )

            # 6. Create one preview.
            preview = create_preview(
                result["left_rectified"],
                result["disparity"],
                result,
                estimator
            )

            elapsed = time.perf_counter() - loop_start

            processing_fps = (
                1.0 / elapsed if elapsed > 0 else 0.0
            )

            cv2.putText(
                preview,
                "Processing FPS: {:.1f}".format(
                    processing_fps
                ),
                (15, PREVIEW_HEIGHT - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 255),
                2
            )

            cv2.imshow(
                WINDOW_NAME,
                preview
            )

            frame_count += 1

            # 7. Keyboard input.
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                print("\nStopping test.")
                break

            elif key == ord("c"):

                selected_roi = None
                drawing = False
                start_point = None
                end_point = None

                print("ROI cleared.")

            # 8. Limit loop FPS.
            elapsed_loop = time.perf_counter() - loop_start

            remaining = FRAME_INTERVAL - elapsed_loop

            if remaining > 0:
                time.sleep(remaining)

    except KeyboardInterrupt:

        print("\nTest stopped by user.")

    except Exception as error:

        print("\nError:", error)
        raise

    finally:

        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()

        print("\nCamera released.")
        print("Total processed frames:", frame_count)


if __name__ == "__main__":
    main()
<<<<<<< HEAD

=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
