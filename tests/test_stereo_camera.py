
#!/usr/bin/env python3
"""
Stereo Camera Test - Jetson Nano IMX219 CSI

Pengujian:
1. Membuka kamera kiri dan kanan.
2. Membaca frame dari kedua kamera.
3. Memeriksa resolusi dan format gambar.
4. Menampilkan preview kamera.
5. Memastikan resource kamera dilepaskan.

Jalankan:
python3 tests/test_stereo_camera.py
"""

import sys
import time
import cv2

from pathlib import Path

# Memastikan project root dapat ditemukan.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.vision.stereo_camera import StereoCamera


def main():

    camera = StereoCamera(
        width=1280,
        height=720,
        framerate=30,
        flip_method=2,
        left_sensor_id=0,
        right_sensor_id=1
    )

    frames_processed = 0

    try:
        print("=" * 55)
        print("STEREO CAMERA TEST - JETSON NANO")
        print("=" * 55)

        print("[INFO] Membuka kedua kamera...")

        camera.open()

        print("[PASS] Kamera kiri dan kanan berhasil dibuka.")

        cv2.namedWindow(
            "Left Camera",
            cv2.WINDOW_NORMAL
        )

        cv2.namedWindow(
            "Right Camera",
            cv2.WINDOW_NORMAL
        )

        print("[INFO] Preview aktif. Tekan Q untuk keluar.")

        while True:

            left_frame, right_frame = camera.read()

            # Validasi frame.
            if left_frame is None or right_frame is None:
                raise RuntimeError(
                    "Frame kamera tidak valid."
                )

            # Validasi resolusi.
            expected_size = (720, 1280, 3)

            if left_frame.shape != expected_size:
                raise RuntimeError(
                    "Resolusi kamera kiri salah: {}".format(
                        left_frame.shape
                    )
                )

            if right_frame.shape != expected_size:
                raise RuntimeError(
                    "Resolusi kamera kanan salah: {}".format(
                        right_frame.shape
                    )
                )

            frames_processed += 1

            # Tampilkan preview.
            cv2.imshow(
                "Left Camera",
                left_frame
            )

            cv2.imshow(
                "Right Camera",
                right_frame
            )

            if frames_processed == 1:
                print("[PASS] Frame pertama berhasil dibaca.")
                print("Left shape : {}".format(left_frame.shape))
                print("Right shape: {}".format(right_frame.shape))

            if frames_processed % 30 == 0:
                print(
                    "[PASS] {} pasangan frame berhasil dibaca.".format(
                        frames_processed
                    )
                )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

        print("\n[INFO] Pengujian dihentikan pengguna.")

    except KeyboardInterrupt:
        print("\n[INFO] Pengujian dihentikan.")

    except Exception as exc:
        print(
            "\n[FAIL] {}: {}".format(
                type(exc).__name__,
                exc
            )
        )

        return 1

    finally:

        print("[INFO] Melepaskan kamera...")

        camera.release()

        cv2.destroyAllWindows()

        print("[INFO] Cleanup selesai.")

    print("\n" + "=" * 55)
    print("HASIL PENGUJIAN")
    print("=" * 55)
    print("Pasangan frame diproses: {}".format(frames_processed))

    if frames_processed > 0:
        print("[PASS] STEREO CAMERA TEST BERHASIL")
        return 0

    print("[FAIL] Tidak ada frame yang berhasil diproses.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
<<<<<<< HEAD

=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
