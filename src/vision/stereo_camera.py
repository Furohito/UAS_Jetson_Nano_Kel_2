
"""
Stereo Camera Manager untuk Jetson Nano.
Menggunakan dua kamera IMX219 CSI melalui GStreamer dan appsink.

Kompatibel dengan:
- Python 3.6+
- Jetson Nano
- OpenCV
- GStreamer melalui PyGObject (gi)

Kamera:
- Left  : sensor-id=0
- Right : sensor-id=1
"""

import time
<<<<<<< HEAD
from src import config
=======
import cv2
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
import numpy as np
import gi

gi.require_version("Gst", "1.0")

from gi.repository import Gst


class StereoCamera:

    def __init__(
        self,
        width=config.IMAGE_WIDTH,
        height=config.IMAGE_HEIGHT,
        framerate=config.CAMERA_FPS,
        flip_method=config.CAMERA_FLIP_METHOD,
        left_sensor_id=config.CAMERA_LEFT_ID,
        right_sensor_id=config.CAMERA_RIGHT_ID
    ):
        self.width = width
        self.height = height
        self.framerate = framerate
        self.flip_method = flip_method

        self.left_sensor_id = left_sensor_id
        self.right_sensor_id = right_sensor_id

        self.left_pipeline = None
        self.right_pipeline = None

        self.left_sink = None
        self.right_sink = None

        self.first_left_sample = None
        self.first_right_sample = None

        self.is_opened = False

        # Inisialisasi GStreamer.
        Gst.init(None)

    # ========================================================
    # GSTREAMER PIPELINE
    # ========================================================

    def _gstreamer_pipeline(self, sensor_id):
        """
        Membuat pipeline GStreamer untuk satu kamera CSI.
        Output menggunakan format BGR agar kompatibel dengan OpenCV.
        """

        return (
            "nvarguscamerasrc sensor-id={} ! "
            "video/x-raw(memory:NVMM),"
            "width={},height={},"
            "framerate={}/1,format=NV12 ! "
            "nvvidconv flip-method={} ! "
            "video/x-raw,format=BGRx,width={},height={} ! "
            "videoconvert ! "
            "video/x-raw,format=BGR ! "
            "appsink name=python_sink "
            "max-buffers=1 drop=true sync=false"
        ).format(
            sensor_id,
            self.width,
            self.height,
            self.framerate,
            self.flip_method,
            self.width,
            self.height
        )

    # ========================================================
    # OPEN CAMERA
    # ========================================================

    def _open_single_camera(self, sensor_id):
        """
        Membuka satu kamera dan menunggu frame pertama.
        """

        pipeline_text = self._gstreamer_pipeline(sensor_id)

        print(
            "[CAMERA] Membuka sensor-id={}".format(sensor_id)
        )

        print(
            "[CAMERA] Pipeline: {}".format(pipeline_text)
        )

        pipeline = Gst.parse_launch(pipeline_text)

        sink = pipeline.get_by_name("python_sink")

        if sink is None:
            pipeline.set_state(Gst.State.NULL)

            raise RuntimeError(
                "Appsink tidak ditemukan pada sensor-id={}.".format(
                    sensor_id
                )
            )

        sink.set_property("emit-signals", False)

        result = pipeline.set_state(Gst.State.PLAYING)

        if result == Gst.StateChangeReturn.FAILURE:
            pipeline.set_state(Gst.State.NULL)

            raise RuntimeError(
                "GStreamer gagal menjalankan sensor-id={}.".format(
                    sensor_id
                )
            )

        # Tunggu frame pertama maksimal 10 detik.
<<<<<<< HEAD
        try:
            sample = self._pull_sample(pipeline, sink, sensor_id, timeout=10.0)
        except BaseException:
            self._stop_pipeline(pipeline)
            raise
=======
        sample = self._pull_sample(
            pipeline,
            sink,
            sensor_id,
            timeout=10.0
        )
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100

        print(
            "[CAMERA] Sensor-id={} berhasil dibuka.".format(
                sensor_id
            )
        )

        return pipeline, sink, sample

    def open(self):
        """
        Membuka kamera kiri dan kanan.

        Return:
            True jika kedua kamera berhasil dibuka.
        """

        if self.is_opened:
            return True

        try:
            # Buka kamera kiri.
            (
                self.left_pipeline,
                self.left_sink,
                self.first_left_sample
            ) = self._open_single_camera(
                self.left_sensor_id
            )

            # Buka kamera kanan.
            (
                self.right_pipeline,
                self.right_sink,
                self.first_right_sample
            ) = self._open_single_camera(
                self.right_sensor_id
            )

            self.is_opened = True

            print("[CAMERA] Stereo camera siap digunakan.")
            print(
                "[CAMERA] Resolusi: {}x{} | FPS: {}".format(
                    self.width,
                    self.height,
                    self.framerate
                )
            )

            return True

        except Exception:
            self.release()
            raise

    # ========================================================
    # READ GSTREAMER SAMPLE
    # ========================================================

    def _pull_sample(
        self,
        pipeline,
        sink,
        sensor_id,
        timeout=5.0
    ):
        """
        Mengambil sample dari appsink.

        Memeriksa pesan error GStreamer selama menunggu frame.
        """

<<<<<<< HEAD
        deadline = time.monotonic() + timeout
        bus = pipeline.get_bus()

        while time.monotonic() < deadline:

            message = bus.timed_pop_filtered(
                0,
=======
        deadline = time.time() + timeout
        bus = pipeline.get_bus()

        while time.time() < deadline:

            message = bus.timed_pop_filtered(
                100 * Gst.MSECOND,
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
                Gst.MessageType.ERROR
            )

            if message is not None:
                error, debug = message.parse_error()

                raise RuntimeError(
                    "Error kamera sensor-id={}: {} ({})".format(
                        sensor_id,
                        error,
                        debug
                    )
                )

            sample = sink.emit(
                "try-pull-sample",
                100 * Gst.MSECOND
            )

            if sample is not None:
                return sample

        raise RuntimeError(
            "Tidak ada frame dari sensor-id={} "
            "dalam {} detik.".format(
                sensor_id,
                timeout
            )
        )

    # ========================================================
    # CONVERT SAMPLE TO OPENCV FRAME
    # ========================================================

    def _sample_to_bgr(self, sample):
        """
        Mengubah Gst.Sample menjadi NumPy BGR image.
        """

        if sample is None:
            raise RuntimeError(
                "Sample kamera kosong."
            )

        caps = sample.get_caps()

        if caps is None or caps.get_size() == 0:
            raise RuntimeError(
                "Caps kamera tidak tersedia."
            )

        structure = caps.get_structure(0)

        width = structure.get_value("width")
        height = structure.get_value("height")
        pixel_format = structure.get_value("format")

        if pixel_format != "BGR":
            raise RuntimeError(
                "Format kamera harus BGR, ditemukan: {}".format(
                    pixel_format
                )
            )

        if width != self.width or height != self.height:
            raise RuntimeError(
                "Resolusi frame tidak sesuai: {}x{}".format(
                    width,
                    height
                )
            )

        buffer = sample.get_buffer()

        if buffer is None:
            raise RuntimeError(
                "Buffer kamera kosong."
            )

        success, mapping = buffer.map(
            Gst.MapFlags.READ
        )

        if not success:
            raise RuntimeError(
                "Gagal membaca buffer kamera."
            )

        try:
            frame_data = np.frombuffer(
                mapping.data,
                dtype=np.uint8
            )

            expected_size = (
                width * height * 3
            )

            if frame_data.size != expected_size:
                raise RuntimeError(
                    "Ukuran buffer tidak sesuai: "
                    "{} byte, seharusnya {} byte.".format(
                        frame_data.size,
                        expected_size
                    )
                )

            frame = frame_data.reshape(
                (height, width, 3)
            ).copy()

        finally:
            buffer.unmap(mapping)

        return frame

    # ========================================================
    # READ STEREO FRAMES
    # ========================================================

    def read(self):
        """
        Mengambil satu frame dari kamera kiri dan kanan.

        Return:
            left_frame, right_frame

        Kedua frame menggunakan format BGR.
        """

        if not self.is_opened:
            raise RuntimeError(
                "Kamera belum dibuka. "
                "Panggil open() terlebih dahulu."
            )

        # Gunakan frame pertama yang sudah diperoleh saat open().
        if self.first_left_sample is not None:
            left_sample = self.first_left_sample
            self.first_left_sample = None

        else:
            left_sample = self._pull_sample(
                self.left_pipeline,
                self.left_sink,
                self.left_sensor_id,
                timeout=5.0
            )

        if self.first_right_sample is not None:
            right_sample = self.first_right_sample
            self.first_right_sample = None

        else:
            right_sample = self._pull_sample(
                self.right_pipeline,
                self.right_sink,
                self.right_sensor_id,
                timeout=5.0
            )

<<<<<<< HEAD
        # PTS relatif terhadap pipeline masing-masing. Konversi ke waktu
        # clock GStreamer bersama sebelum membandingkan kedua exposure.
        deadline = time.monotonic() + 2
        while True:
            left_time = self._timestamp(self.left_pipeline, left_sample)
            right_time = self._timestamp(self.right_pipeline, right_sample)
            if abs(left_time - right_time) <= config.MAX_PAIR_SKEW_MS * Gst.MSECOND:
                break
            if time.monotonic() >= deadline:
                raise RuntimeError("Timestamp kedua kamera tidak berpasangan.")
            if left_time < right_time:
                left_sample = self._pull_sample(self.left_pipeline, self.left_sink,
                                                self.left_sensor_id, timeout=1.0)
            else:
                right_sample = self._pull_sample(self.right_pipeline, self.right_sink,
                                                 self.right_sensor_id, timeout=1.0)

=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
        left_frame = self._sample_to_bgr(
            left_sample
        )

        right_frame = self._sample_to_bgr(
            right_sample
        )

        return left_frame, right_frame

<<<<<<< HEAD
    @staticmethod
    def _timestamp(pipeline, sample):
        pts = sample.get_buffer().pts
        if pts == Gst.CLOCK_TIME_NONE:
            raise RuntimeError("Kamera tidak memberikan timestamp PTS.")
        running = sample.get_segment().to_running_time(Gst.Format.TIME, pts)
        if running == Gst.CLOCK_TIME_NONE:
            raise RuntimeError("Timestamp frame di luar segmen GStreamer.")
        return pipeline.get_base_time() + running

=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
    # ========================================================
    # RELEASE CAMERA
    # ========================================================

    def _stop_pipeline(self, pipeline):
        """
        Menghentikan pipeline GStreamer.
        """

        if pipeline is not None:
            pipeline.set_state(
                Gst.State.NULL
            )

            pipeline.get_state(
                2 * Gst.SECOND
            )

    def release(self):
        """
        Menghentikan kedua kamera dan melepaskan resource.
        Aman dipanggil lebih dari satu kali.
        """

        for pipeline in [
            self.left_pipeline,
            self.right_pipeline
        ]:
            try:
                self._stop_pipeline(pipeline)

            except Exception as exc:
                print(
                    "[CAMERA] Peringatan saat release: {}".format(
                        exc
                    )
                )

        self.left_pipeline = None
        self.right_pipeline = None

        self.left_sink = None
        self.right_sink = None

        self.first_left_sample = None
        self.first_right_sample = None

        self.is_opened = False

        print("[CAMERA] Kedua kamera telah dihentikan.")

    # ========================================================
    # CONTEXT MANAGER
    # ========================================================

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()
        return False
