
"""
Stereo Camera Manager untuk Jetson Nano.
Menggunakan dua kamera IMX219 CSI melalui GStreamer.
Kompatibel dengan Python 3.6+ dan OpenCV.
"""

import cv2
import time


class StereoCamera:

    def __init__(
        self,
        width=1280,
        height=720,
        framerate=30,
        flip_method=2,
        left_sensor_id=0,
        right_sensor_id=1
    ):
        self.width = width
        self.height = height
        self.framerate = framerate
        self.flip_method = flip_method

        self.left_sensor_id = left_sensor_id
        self.right_sensor_id = right_sensor_id

        self.left_camera = None
        self.right_camera = None

        self.is_opened = False

    def _gstreamer_pipeline(self, sensor_id):
        """
        Membuat pipeline GStreamer untuk satu kamera CSI.
        """

        return (
            "nvarguscamerasrc sensor-id={} ! "
            "video/x-raw(memory:NVMM), "
            "width=(int){}, height=(int){}, "
            "format=(string)NV12, "
            "framerate=(fraction){}/1 ! "
            "nvvidconv flip-method={} ! "
            "video/x-raw, width=(int){}, height=(int){}, "
            "format=(string)BGRx ! "
            "videoconvert ! "
            "video/x-raw, format=(string)BGR ! "
            "appsink drop=true max-buffers=1 sync=false"
        ).format(
            sensor_id,
            self.width,
            self.height,
            self.framerate,
            self.flip_method,
            self.width,
            self.height
        )

    def open(self):
        """Membuka kamera kiri dan kanan."""

        if self.is_opened:
            return True

        left_pipeline = self._gstreamer_pipeline(
            self.left_sensor_id
        )

        right_pipeline = self._gstreamer_pipeline(
            self.right_sensor_id
        )

        try:
            self.left_camera = cv2.VideoCapture(
                left_pipeline,
                cv2.CAP_GSTREAMER
            )

            if not self.left_camera.isOpened():
                raise RuntimeError(
                    "Kamera kiri gagal dibuka."
                )

            self.right_camera = cv2.VideoCapture(
                right_pipeline,
                cv2.CAP_GSTREAMER
            )

            if not self.right_camera.isOpened():
                raise RuntimeError(
                    "Kamera kanan gagal dibuka."
                )

            self.is_opened = True

            # Beri waktu kamera melakukan inisialisasi.
            time.sleep(1.0)

            return True

        except Exception:
            self.release()
            raise

    def read(self):
        """
        Mengambil satu frame dari kamera kiri dan kanan.

        Return:
            left_frame, right_frame
        """

        if not self.is_opened:
            raise RuntimeError(
                "Kamera belum dibuka. Panggil open() terlebih dahulu."
            )

        left_ok, left_frame = self.left_camera.read()
        right_ok, right_frame = self.right_camera.read()

        if not left_ok or left_frame is None:
            raise RuntimeError(
                "Gagal mengambil frame kamera kiri."
            )

        if not right_ok or right_frame is None:
            raise RuntimeError(
                "Gagal mengambil frame kamera kanan."
            )

        return left_frame, right_frame

    def release(self):
        """Melepaskan resource kedua kamera."""

        if self.left_camera is not None:
            self.left_camera.release()
            self.left_camera = None

        if self.right_camera is not None:
            self.right_camera.release()
            self.right_camera = None

        self.is_opened = False

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()
        return False
