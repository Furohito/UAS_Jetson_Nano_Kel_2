
"""
Laser Controller untuk UAS AI for Robotics.
Kompatibel dengan Python 3.6+ dan Jetson.GPIO.

WIRING LASER MODULE (JETSON NANO):
    Laser Module:
        VCC  -> External 5V (sesuaikan spesifikasi modul)
        GND  -> GND Jetson Nano
        IN   -> Pin 15 (BOARD / GPIO22)

    Catatan:
        - Gunakan transistor/MOSFET atau driver jika diperlukan.
        - Satukan GND power supply dengan GND Jetson Nano.
        - Jangan memasok laser langsung dari pin GPIO.
"""

class LaserController:
    def __init__(self, laser_pin=15, active_high=True):
        self.laser_pin = laser_pin
        self.active_high = active_high

        self.GPIO = None
        self.initialized = False
        self.is_on = False

    def _get_level(self, enabled):
        """Mengubah status laser menjadi level GPIO."""
        if enabled:
            return self.GPIO.HIGH if self.active_high else self.GPIO.LOW

        return self.GPIO.LOW if self.active_high else self.GPIO.HIGH

    def initialize(self):
        """Menyiapkan GPIO dan memastikan laser mati."""
        if self.initialized:
            return

        try:
            import Jetson.GPIO as GPIO
            self.GPIO = GPIO

            GPIO.setmode(GPIO.BOARD)

            # Kondisi awal harus OFF.
            GPIO.setup(
                self.laser_pin,
                GPIO.OUT,
                initial=self._get_level(False)
            )

            self.initialized = True
            self.is_on = False

            print("[LASER] Initialized - OFF")

        except Exception:
            self.close()
            raise

    def set_laser(self, enabled, target_valid=False):
        """
        Mengatur laser.

        Laser hanya boleh menyala jika target_valid=True.
        """
        if not self.initialized:
            raise RuntimeError("Laser belum diinisialisasi.")

        if enabled and not target_valid:
            self.laser_off()
            print("[LASER] Activation rejected: invalid target")
            return False

        self.GPIO.output(
            self.laser_pin,
            self._get_level(enabled)
        )

        self.is_on = bool(enabled)

        if self.is_on:
            print("[LASER] ON")
        else:
            print("[LASER] OFF")

        return True

    def laser_on(self, target_valid=False):
        """Mengaktifkan laser hanya untuk target valid."""
        return self.set_laser(
            enabled=True,
            target_valid=target_valid
        )

    def laser_off(self):
        """Mematikan laser."""
        if not self.initialized:
            return

        self.GPIO.output(
            self.laser_pin,
            self._get_level(False)
        )

        self.is_on = False

    def close(self):
        """Mematikan laser dan membersihkan GPIO."""
        if self.GPIO is not None:
            try:
                if self.initialized:
                    self.laser_off()
                    self.GPIO.cleanup(self.laser_pin)
            finally:
                self.initialized = False
                self.is_on = False

        print("[LASER] Shutdown")

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
