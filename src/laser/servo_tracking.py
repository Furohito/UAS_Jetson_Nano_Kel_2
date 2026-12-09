"""Ikuti posisi target pada gambar dengan gerakan servo bertahap."""
from src import config


class ServoTracker:
    def __init__(self, servo):
        self.servo = servo
        self.pan = 90.0
        self.tilt = 90.0
        self.last_update = None

    def update(self, box, width, height, now):
        # Target hilang: tahan posisi terakhir, tanpa mengirim perintah baru.
        if box is None:
            return
        if width <= 0 or height <= 0:
            raise ValueError("Ukuran frame harus positif.")
        if self.last_update is not None and now - self.last_update < config.SERVO_INTERVAL_S:
            return
        self.last_update = now
        x, y, w, h = box
        error_x = (x + w / 2.0 - width / 2.0) / (width / 2.0)
        error_y = (y + h / 2.0 - height / 2.0) / (height / 2.0)
        pan, tilt = self.pan, self.tilt
        if abs(error_x) > config.SERVO_DEADBAND:
            pan += config.SERVO_PAN_DIRECTION * config.SERVO_STEP_DEGREES * max(-1, min(1, error_x))
        if abs(error_y) > config.SERVO_DEADBAND:
            tilt += config.SERVO_TILT_DIRECTION * config.SERVO_STEP_DEGREES * max(-1, min(1, error_y))
        pan = max(self.servo.min_angle, min(self.servo.max_angle, pan))
        tilt = max(self.servo.min_angle, min(self.servo.max_angle, tilt))
        if (pan, tilt) != (self.pan, self.tilt):
            self.servo.move(pan, tilt)
            self.pan, self.tilt = pan, tilt
