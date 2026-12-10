"""Legacy protocol retained for its tests; src.main uses Firmata instead."""
import os
import time

from src import config


class ArduinoController:
    def __init__(self, port=None, baudrate=None, width=None, height=None,
                 interval=None, clock=None):
        self.port = port or os.environ.get("ARDUINO_SERIAL_PORT", config.ARDUINO_SERIAL_PORT)
        self.baudrate = baudrate or config.ARDUINO_BAUDRATE
        self.width = width or config.IMAGE_WIDTH
        self.height = height or config.IMAGE_HEIGHT
        self.interval = config.ARDUINO_TRACK_INTERVAL_S if interval is None else interval
        self.clock = clock or time.monotonic
        self.connection = None
        self.ready_at = 0
        self.last_track = None
        self.target_active = False

    def initialize(self):
        try:
            import serial
            # exclusive is supported on POSIX; no second application may own the port.
            options = dict(timeout=0, write_timeout=0)
            if os.name == "posix":
                options["exclusive"] = True
            self.connection = serial.Serial(self.port, self.baudrate, **options)
            # Uno resets when DTR opens. Never queue stale commands during boot.
            self.ready_at = self.clock() + 2.0
            print("[ARDUINO] {} dibuka; menunggu reset Uno.".format(self.port))
        except Exception as exc:
            self.connection = None
            print("[ARDUINO] Tidak terhubung: {}".format(exc))
        return self

    def _send(self, command):
        if self.connection is None or self.clock() < self.ready_at:
            return False
        try:
            data = (command + "\n").encode("utf-8")
            # Discard queued output so a slow link never replays stale positions.
            self.connection.reset_output_buffer()
            if self.connection.write(data) != len(data):
                raise IOError("Penulisan serial tidak lengkap")
            return True
        except Exception as exc:
            print("[ARDUINO] Serial terputus: {}".format(exc))
            try:
                self.connection.close()
            except Exception:
                pass
            self.connection = None
            return False

    def track(self, x, y):
        if (not isinstance(x, int) or not isinstance(y, int) or
                not 0 <= x < self.width or not 0 <= y < self.height):
            raise ValueError("Koordinat di luar resolusi gambar.")
        now = self.clock()
        if self.last_track is not None and now - self.last_track < self.interval:
            return False
        if self._send("TRACK,{},{}".format(x, y)):
            self.last_track = now
            self.target_active = True
            return True
        return False

    def stop(self):
        self.target_active = False
        self.last_track = None
        return self._send("STOP")

    def update(self, centroid):
        if centroid is None:
            if self.target_active:
                self.stop()
        else:
            self.track(int(centroid[0]), int(centroid[1]))

    def laser_off(self):
        return self._send("LASER,0")

    def close(self):
        if self.connection is not None:
            # STOP itself turns laser off. Do not discard it when sending LASER,0.
            self.stop()
            if self.connection is not None:
                try:
                    self.connection.write(b"LASER,0\n")
                except Exception:
                    pass
                try:
                    self.connection.close()
                except Exception:
                    pass
                self.connection = None

    def __enter__(self):
        return self.initialize()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
