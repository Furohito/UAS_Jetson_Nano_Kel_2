
"""
Live Stereo Depth Testing
UAS AI for Robotics

Kamera:
- Dual IMX219 CSI
- Jetson Nano

Fungsi:
- Stereo rectification
- Disparity calculation
- Depth estimation

Kontrol:
Q = Keluar
"""

import cv2
import numpy as np

from src.vision.stereo_camera import StereoCamera
from src.vision.measure_depth import StereoDepthEstimator


def get_center_depth(depth_map):
    """Mengambil median depth dari area 11x11 piksel."""

    height, width = depth_map.shape

    x = width // 2
    y = height // 2

    roi = depth_map[
        max(0, y - 5):min(height, y + 6),
        max(0, x - 5):min(width, x + 6)
    ]

    valid_depth = roi[
        np.isfinite(roi) &
        (roi >= 0.30) &
        (roi <= 1.00)
    ]

    if valid_depth.size == 0:
        return None

    return float(np.median(valid_depth))


def main():

    camera = None

    try:
        print("=" * 50)
        print("UAS AI FOR ROBOTICS")
        print("LIVE STEREO DEPTH TEST")
        print("=" * 50)

        print("[SYSTEM] Initializing depth estimator...")
        estimator = StereoDepthEstimator()

        print("[SYSTEM] Initializing stereo camera...")
        camera = StereoCamera()

        print("[SYSTEM] Opening IMX219 cameras...")
        camera.open()

        print("[SYSTEM] Cameras opened successfully.")
        print("[INFO] Press Q to exit.")

        while True:

            left, right = camera.read()

            if left is None or right is None:
                print("[ERROR] Camera frame unavailable.")
                break

            result = estimator.compute(left, right)

            depth_map = result["depth_map"]
            disparity = result["disparity"]

            distance = get_center_depth(depth_map)

            display = result["left_rectified"].copy()

            height, width = display.shape[:2]

            center_x = width // 2
            center_y = height // 2

            cv2.circle(
                display,
                (center_x, center_y),
                8,
                (0, 255, 0),
                2
            )

            if distance is not None:
                text = "Depth: {:.1f} cm".format(
                    distance * 100.0
                )
            else:
                text = "Depth: Invalid"

            cv2.putText(
                display,
                text,
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            disparity_view = (
                estimator.create_disparity_visualization(
                    disparity
                )
            )

            cv2.imshow(
                "Rectified Left - Live Depth",
                display
            )

            cv2.imshow(
                "Stereo Disparity",
                disparity_view
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("[SYSTEM] Exit requested.")
                break

    except KeyboardInterrupt:
        print("\n[SYSTEM] Program interrupted.")

    except Exception as error:
        print("[ERROR] {}".format(error))

    finally:

        if camera is not None:
            try:
                camera.release()
                print("[SYSTEM] Cameras released.")
            except Exception as error:
                print("[WARNING] Release error: {}".format(error))

        cv2.destroyAllWindows()

        print("[SYSTEM] Live depth test finished.")


if __name__ == "__main__":
    main()

