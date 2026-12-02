
"""
Servo Controller untuk dua SG90 pada Jetson Nano.

GPIO numbering : BOARD
PWM frequency  : 50 Hz
Pan servo      : Physical pin 33
Tilt servo     : Physical pin 32

Catatan:
Pengujian fisik harus dilakukan pada Jetson Nano.
"""

import math


class ServoController:

    PWM_FREQUENCY = 50.0
    PERIOD_MS = 1000.0 / PWM_FREQUENCY

    def __init__(
        self,
        pan_pin=33,
        tilt_pin=32,
        min_angle=10.0,
        max_angle=170.0,
        min_pulse_ms=1.0,
        max_pulse_ms=2.0
    ):
        self.pan_pin = pan_pin
        self.tilt_pin = tilt_pin

        self.min_angle = float(min_angle)
        self.max_angle = float(max_angle)

        self.min_pulse_ms = float(min_pulse_ms)
        self.max_pulse_ms = float(max_pulse_ms)

        self.gpio = None
        self.pan_pwm = None
        self.tilt_pwm = None
        self.initialized = False

        if self.pan_pin == self.tilt_pin:
            raise ValueError("Pin pan dan tilt tidak boleh sama.")

        if self.min_angle >= self.max_angle:
            raise ValueError("Batas sudut tidak valid.")

        if not (0 < self.min_pulse_ms < self.max_pulse_ms):
            raise ValueError("Konfigurasi pulse tidak valid.")

        if self.max_pulse_ms >= self.PERIOD_MS:
            raise ValueError("Pulse melebihi periode PWM.")

    @staticmethod
    def _validate_number(value):
        value = float(value)

        if not math.isfinite(value):
            raise ValueError("Nilai sudut harus finite.")

        return value

    def angle_to_duty_cycle(self, angle):
        """
        Konversi sudut servo menjadi duty cycle (%).

        Pulse default:
            1.0 ms = batas sudut minimum
            2.0 ms = batas sudut maksimum
        """

        angle = self._validate_number(angle)

        if not self.min_angle <= angle <= self.max_angle:
            raise ValueError(
                "Sudut harus berada antara {} dan {} derajat.".format(
                    self.min_angle,
                    self.max_angle
                )
            )

        ratio = (
            (angle - self.min_angle) /
            (self.max_angle - self.min_angle)
        )

        pulse_ms = (
            self.min_pulse_ms +
            ratio * (self.max_pulse_ms - self.min_pulse_ms)
        )

        duty_cycle = (
            pulse_ms / self.PERIOD_MS
        ) * 100.0

        return duty_cycle

    def initialize(self):
        """Inisialisasi GPIO dan PWM."""

        if self.initialized:
            return

        try:
            import Jetson.GPIO as GPIO
        except ImportError:
            raise RuntimeError(
                "Jetson.GPIO tidak tersedia. "
                "Jalankan modul ini pada Jetson Nano."
            )

        self.gpio = GPIO

        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BOARD)

            GPIO.setup(self.pan_pin, GPIO.OUT)
            GPIO.setup(self.tilt_pin, GPIO.OUT)

            self.pan_pwm = GPIO.PWM(
                self.pan_pin,
                self.PWM_FREQUENCY
            )

            self.tilt_pwm = GPIO.PWM(
                self.tilt_pin,
                self.PWM_FREQUENCY
            )

            self.pan_pwm.start(0)
            self.tilt_pwm.start(0)

            self.initialized = True

            # Posisi awal kedua servo.
            self.center()

        except Exception:
            self.close()
            raise

    def set_pan(self, angle):
        if not self.initialized:
            raise RuntimeError("Servo belum diinisialisasi.")

        duty = self.angle_to_duty_cycle(angle)
        self.pan_pwm.ChangeDutyCycle(duty)

    def set_tilt(self, angle):
        if not self.initialized:
            raise RuntimeError("Servo belum diinisialisasi.")

        duty = self.angle_to_duty_cycle(angle)
        self.tilt_pwm.ChangeDutyCycle(duty)

    def move(self, pan_angle, tilt_angle):
        """Menggerakkan kedua servo."""

        if not self.initialized:
            raise RuntimeError("Servo belum diinisialisasi.")

        # Validasi kedua sudut sebelum mengirim perintah.
        pan_duty = self.angle_to_duty_cycle(pan_angle)
        tilt_duty = self.angle_to_duty_cycle(tilt_angle)

        self.pan_pwm.ChangeDutyCycle(pan_duty)
        self.tilt_pwm.ChangeDutyCycle(tilt_duty)

    def center(self):
        """Mengembalikan kedua servo ke posisi tengah."""

        self.move(90.0, 90.0)

    def close(self):
        """Menghentikan PWM dan membersihkan GPIO."""

        if self.pan_pwm is not None:
            self.pan_pwm.stop()
            self.pan_pwm = None

        if self.tilt_pwm is not None:
            self.tilt_pwm.stop()
            self.tilt_pwm = None

        if self.gpio is not None:
            try:
                self.gpio.cleanup(
                    [self.pan_pin, self.tilt_pin]
                )
            finally:
                self.gpio = None

        self.initialized = False

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
