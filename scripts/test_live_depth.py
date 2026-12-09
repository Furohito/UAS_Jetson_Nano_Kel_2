
"""
Live Stereo Depth Testing
UAS AI for Robotics

<<<<<<< HEAD
Kamera:
- Dual IMX219 CSI
- Jetson Nano

Fungsi:
- Stereo rectification
- Disparity calculation
- Depth estimation

Kontrol:
Q = Keluar
=======
Fungsi:
1. Membuka dua kamera stereo.
2. Melakukan stereo rectification.
3. Menghitung disparity menggunakan StereoSGBM.
4. Mengestimasi jarak objek dalam centimeter.
5. Menampilkan Rectified Left dan Disparity.

Kontrol:
Q = Keluar dari program.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
"""

import cv2
import numpy as np

from src.vision.stereo_camera import StereoCamera
from src.vision.measure_depth import StereoDepthEstimator


def get_center_depth(depth_map):
<<<<<<< HEAD
    """Mengambil median depth dari area 11x11 piksel."""
=======
    """
    Mengambil median depth dari area 11x11 piksel
    di sekitar titik tengah gambar.

    Return:
        float: Jarak dalam meter.
        None: Jika tidak ada depth yang valid.
    """
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100

    height, width = depth_map.shape

    x = width // 2
    y = height // 2

<<<<<<< HEAD
=======
    # Area 11x11 piksel.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
    roi = depth_map[
        max(0, y - 5):min(height, y + 6),
        max(0, x - 5):min(width, x + 6)
    ]

<<<<<<< HEAD
=======
    # Ambil depth yang valid dalam rentang 30-100 cm.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
    valid_depth = roi[
        np.isfinite(roi) &
        (roi >= 0.30) &
        (roi <= 1.00)
    ]

    if valid_depth.size == 0:
        return None

    return float(np.median(valid_depth))


def main():

<<<<<<< HEAD
=======
    estimator = None
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
    camera = None

    try:
        print("=" * 50)
        print("UAS AI FOR ROBOTICS")
        print("LIVE STEREO DEPTH TEST")
        print("=" * 50)

<<<<<<< HEAD
        print("[SYSTEM] Initializing depth estimator...")
        estimator = StereoDepthEstimator()

        print("[SYSTEM] Initializing stereo camera...")
        camera = StereoCamera()

        print("[SYSTEM] Opening IMX219 cameras...")
        camera.open()

        print("[SYSTEM] Cameras opened successfully.")
=======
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
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
        print("[INFO] Press Q to exit.")

        while True:

<<<<<<< HEAD
            left, right = camera.read()

            if left is None or right is None:
                print("[ERROR] Camera frame unavailable.")
                break

            result = estimator.compute(left, right)

            depth_map = result["depth_map"]
            disparity = result["disparity"]

            distance = get_center_depth(depth_map)

=======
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
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
            display = result["left_rectified"].copy()

            height, width = display.shape[:2]

            center_x = width // 2
            center_y = height // 2

<<<<<<< HEAD
=======
            # Tampilkan titik pengukuran.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
            cv2.circle(
                display,
                (center_x, center_y),
                8,
                (0, 255, 0),
                2
            )

<<<<<<< HEAD
=======
            # Tampilkan hasil jarak.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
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

<<<<<<< HEAD
=======
            # Visualisasi disparity.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
            disparity_view = (
                estimator.create_disparity_visualization(
                    disparity
                )
            )

<<<<<<< HEAD
=======
            # Tampilkan kedua hasil.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
            cv2.imshow(
                "Rectified Left - Live Depth",
                display
            )

            cv2.imshow(
                "Stereo Disparity",
                disparity_view
            )

<<<<<<< HEAD
=======
            # Tekan Q untuk keluar.
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("[SYSTEM] Exit requested.")
                break

    except KeyboardInterrupt:
        print("\n[SYSTEM] Program interrupted.")

    except Exception as error:
        print("[ERROR] {}".format(error))

    finally:

<<<<<<< HEAD
        if camera is not None:
            try:
                camera.release()
                print("[SYSTEM] Cameras released.")
            except Exception as error:
                print("[WARNING] Release error: {}".format(error))
=======
        # Tutup kamera jika objek berhasil dibuat.
        if camera is not None:
            try:
                camera.close()
                print("[SYSTEM] Stereo camera closed.")
            except Exception as error:
                print("[WARNING] Camera close error: {}".format(error))
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100

        cv2.destroyAllWindows()

        print("[SYSTEM] Live depth test finished.")


if __name__ == "__main__":
    main()
<<<<<<< HEAD

=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
