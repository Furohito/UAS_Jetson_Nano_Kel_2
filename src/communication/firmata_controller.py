"""Kontrol Firmata pan/tilt dan laser aktif selama koneksi aplikasi."""
import math
import os
import time

from src import config
from src.laser.coordinate_mapping import CoordinateMapper


class FirmataController:
    def __init__(self, board_factory=None, clock=None, sleeper=None):
        self.board_factory = board_factory
        self.clock = clock or time.monotonic
        self.sleep = sleeper or time.sleep
        self.board = None
        self.pan_pin = self.tilt_pin = self.laser_pin = None
        self.laser_on = False
        self.pan = config.POINTER_PAN_CENTER
        self.tilt = config.POINTER_TILT_CENTER
        self.last_update = None
        self.status = "Firmata tidak terhubung"
        self.mapper = CoordinateMapper(
            pan_center=self.pan, tilt_center=self.tilt,
            pan_min=config.SERVO_MIN_ANGLE, pan_max=config.SERVO_MAX_ANGLE,
            tilt_min=config.SERVO_MIN_ANGLE, tilt_max=config.SERVO_MAX_ANGLE,
            pan_direction=config.SERVO_PAN_DIRECTION,
            tilt_direction=config.SERVO_TILT_DIRECTION)

    def initialize(self):
        try:
            if self.board_factory is None:
                import pyfirmata
                self.board_factory = pyfirmata.Arduino
            port = os.environ.get("ARDUINO_SERIAL_PORT", config.ARDUINO_SERIAL_PORT)
            self.board = self.board_factory(port, baudrate=config.FIRMATA_BAUDRATE)
            self.laser_pin = self.board.get_pin("d:{}:o".format(config.FIRMATA_LASER_PIN))
            self.laser_pin.write(0)
            if config.ENABLE_SERVO:
                self.pan_pin = self.board.get_pin("d:{}:s".format(config.FIRMATA_PAN_PIN))
                self.tilt_pin = self.board.get_pin("d:{}:s".format(config.FIRMATA_TILT_PIN))
                self.center()
            if config.ENABLE_LASER:
                self.laser_pin.write(1)
                self.laser_on = True
            self.status = "Menunggu target" if config.POINTER_CALIBRATED else "Kalibrasi pointer diperlukan"
        except Exception as exc:
            self.status = "Firmata gagal: {}".format(exc)
            self.close(center=False)
            print("[FIRMATA] " + self.status)
        return self

    def stop(self, reason="Target/depth tidak valid"):
        self.status = reason
        self.last_update = None

    def center(self):
        """Perintah tengah terbuka; SG90 tidak memberi umpan balik posisi."""
        if self.board is None or self.pan_pin is None or self.tilt_pin is None:
            raise RuntimeError("Servo belum terhubung.")
        self.pan_pin.write(self.mapper.pan_center)
        self.tilt_pin.write(self.mapper.tilt_center)
        self.pan, self.tilt = self.mapper.pan_center, self.mapper.tilt_center
        self.last_update = None
        print("[SERVO] Perintah center PAN {:.0f}, TILT {:.0f}".format(self.pan, self.tilt))
        self.sleep(config.SERVO_CENTER_WAIT_S)

    def _move(self, pan_target, tilt_target, mode):
        now = self.clock()
        self.status = "Tracking {}".format(mode)
        elapsed = (config.ARDUINO_TRACK_INTERVAL_S if self.last_update is None
                   else max(0.0, now - self.last_update))
        if elapsed < config.ARDUINO_TRACK_INTERVAL_S:
            return
        step = min(config.FIRMATA_MAX_STEP_DEG, config.SERVO_SPEED_DEG_PER_S *
                   min(elapsed, config.SERVO_MAX_ELAPSED_S))
        pan = self.pan + max(-step, min(step, pan_target - self.pan))
        tilt = self.tilt + max(-step, min(step, tilt_target - self.tilt))
        self.pan_pin.write(pan)
        self.tilt_pin.write(tilt)
        self.pan, self.tilt = pan, tilt
        self.last_update = now

    def update(self, xyz):
        if self.board is None:
            return
        if not config.ENABLE_SERVO:
            self.status = "Servo nonaktif; laser {}".format("ON" if self.laser_on else "OFF")
            return
        if xyz is None:
            self.stop()
            return
        if not config.POINTER_CALIBRATED:
            self.stop("Kalibrasi pointer diperlukan")
            return
        try:
            depth = float(xyz["Z"])
            if not config.MIN_DEPTH_M <= depth <= config.MAX_DEPTH_M:
                raise ValueError("Depth di luar rentang")
            values = [float(xyz[k]) - offset for k, offset in
                      zip(("X", "Y", "Z"), config.POINTER_OFFSET_M)]
            if not all(math.isfinite(v) for v in values) or values[2] <= 0:
                raise ValueError("XYZ tidak valid")
            angles = self.mapper.map_xyz(*values)
            if (angles["pan"] != angles["pan_raw"] or
                    angles["tilt"] != angles["tilt_raw"]):
                self.stop("Target di luar batas servo")
                return
            self._move(angles["pan"], angles["tilt"], "3D")
        except (ValueError, TypeError, KeyError):
            self.stop("XYZ tidak valid")
        except Exception as exc:
            self.close(center=False)
            self.status = "Firmata terputus: {}".format(exc)

    def update_2d(self, centroid, width, height):
        """Arah perkiraan dari piksel; tidak menggunakan jarak atau offset."""
        if self.board is None:
            return
        if not config.ENABLE_SERVO:
            self.status = "Servo nonaktif"
            return
        if not config.POINTER_CALIBRATED:
            self.stop("Kalibrasi pointer diperlukan")
            return
        try:
            x, y = (float(v) for v in centroid)
            width, height = float(width), float(height)
            if (not all(math.isfinite(v) for v in (x, y, width, height)) or
                    width <= 1 or height <= 1 or
                    not 0 <= x < width or not 0 <= y < height):
                raise ValueError("Koordinat gambar tidak valid")
            ex = 2.0 * x / (width - 1) - 1.0
            ey = 1.0 - 2.0 * y / (height - 1)
            pan = self.mapper.pan_center + self.mapper.pan_direction * ex * config.FALLBACK_2D_HALF_PAN_DEG
            tilt = self.mapper.tilt_center + self.mapper.tilt_direction * ey * config.FALLBACK_2D_HALF_TILT_DEG
            pan = max(self.mapper.pan_min, min(self.mapper.pan_max, pan))
            tilt = max(self.mapper.tilt_min, min(self.mapper.tilt_max, tilt))
            self._move(pan, tilt, "2D")
        except (ValueError, TypeError, KeyError):
            self.stop("Koordinat 2D tidak valid")
        except Exception as exc:
            self.close(center=False)
            self.status = "Firmata terputus: {}".format(exc)

    def close(self, center=True):
        if self.board is not None:
            try:
                if self.laser_pin is not None:
                    self.laser_pin.write(0)
            except Exception:
                pass
            if center and self.pan_pin is not None and self.tilt_pin is not None:
                try:
                    self.center()
                except Exception as exc:
                    print("[SERVO] Tidak dapat kembali ke center: {}".format(exc))
            try:
                self.board.exit()
            except Exception:
                pass
        self.board = None
        self.pan_pin = self.tilt_pin = self.laser_pin = None
        self.laser_on = False

    def __enter__(self):
        return self.initialize()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
