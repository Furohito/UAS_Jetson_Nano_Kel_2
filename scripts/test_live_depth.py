
"""
Live Stereo Depth Testing
UAS AI for Robotics

Fungsi:
1. Membuka dua kamera stereo.
2. Melakukan stereo rectification.
3. Menghitung disparity menggunakan StereoSGBM.
4. Mengestimasi jarak objek dalam centimeter.
5. Menampilkan Rectified Left dan Disparity.

Kontrol:
Q = Keluar dari program.
"""

import cv2
import numpy as np

from src.vision.stereo_camera import StereoCamera
from src.vision.measure_depth import StereoDepthEstimator


def get_center_depth(depth_map):
    """
    Mengambil median depth dari area 11x11 piksel
    di sekitar titik tengah gambar.

    Return:
        float: Jarak dalam meter.
        None: Jika tidak ada depth yang valid.
    """

    height, width = depth_map.shape

    x = width // 2
    y = height // 2

    # Area 11x11 piksel.
    roi = depth_map[
        max(0, y - 5):min(height, y + 6),
        max(0, x - 5):min(width, x + 6)
    ]

    # Ambil depth yang valid dalam rentang 30-100 cm.
    valid_depth = roi[
        np.isfinite(roi) &
        (roi >= 0.30) &
        (roi <= 1.00)
    ]

    if valid_depth.size == 0:
        return None

    return float(np.median(valid_depth))


def main():

    estimator = None
    camera = None

    try:
        print("=" * 50)
        print("UAS AI FOR ROBOTICS")
        print("LIVE STEREO DEPTH TEST")
        print("=" * 50)

        # Inisialisasi estimator.
        print("[SYSTEM] Initializing depth estimator...")
        estimator = StereoDepthEstimator()

        # Inisialisasi kamera.
        print("[SYSTEM] Initializing stereo camera...")
        camera = StereoCamera()

        # Membuka kamera sebelum membaca frame.
        print("[SYSTEM] Opening stereo cameras...")
        camera.open()

        print("[SYSTEM] Stereo cameras opened successfully.")
        print("[INFO] Press Q to exit.")

        while True:

            # Membaca frame kamera kiri dan kanan.
            left, right = camera.read()

            if left is None or right is None:
                print("[ERROR] Frame kamera tidak tersedia.")
                break

            # Menghitung disparity dan depth.
            result = estimator.compute(left, right)

            if result is None:
                print("[WARNING] Depth computation failed.")
                continue

            depth_map = result["depth_map"]
            disparity = result["disparity"]

            # Mengambil jarak pada titik tengah.
            distance = get_center_depth(depth_map)

            # Salin gambar rectified untuk visualisasi.
            display = result["left_rectified"].copy()

            height, width = display.shape[:2]

            center_x = width // 2
            center_y = height // 2

            # Tampilkan titik pengukuran.
            cv2.circle(
                display,
                (center_x, center_y),
                8,
                (0, 255, 0),
                2
            )

            # Tampilkan hasil jarak.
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

            # Visualisasi disparity.
            disparity_view = (
                estimator.create_disparity_visualization(
                    disparity
                )
            )

            # Tampilkan kedua hasil.
            cv2.imshow(
                "Rectified Left - Live Depth",
                display
            )

            cv2.imshow(
                "Stereo Disparity",
                disparity_view
            )

            # Tekan Q untuk keluar.
            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("[SYSTEM] Exit requested.")
                break

    except KeyboardInterrupt:
        print("\n[SYSTEM] Program interrupted.")

    except Exception as error:
        print("[ERROR] {}".format(error))

    finally:

        # Tutup kamera jika objek berhasil dibuat.
        if camera is not None:
            try:
                camera.close()
                print("[SYSTEM] Stereo camera closed.")
            except Exception as error:
                print("[WARNING] Camera close error: {}".format(error))

        cv2.destroyAllWindows()

        print("[SYSTEM] Live depth test finished.")


if __name__ == "__main__":
    main()
