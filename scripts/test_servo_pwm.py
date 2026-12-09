"""Uji servo Jetson: jalankan dari root dengan python3 -m scripts.test_servo_pwm."""
import time

from src import config
from src.laser.servo_control import ServoController


def main():
    minimum = max(45.0, config.SERVO_MIN_ANGLE)
    maximum = min(135.0, config.SERVO_MAX_ANGLE)
    if not minimum <= 90.0 <= maximum or minimum >= maximum:
        raise ValueError("Batas servo harus mencakup 90 derajat.")

    print("Uji PWM 50 Hz: pan pin {}, tilt pin {} (BOARD)".format(
        config.SERVO_PAN_PIN, config.SERVO_TILT_PIN), flush=True)
    print("Servo akan bergerak. Pastikan area gerak aman; Ctrl+C untuk berhenti.",
          flush=True)

    # Rumus SG90: duty = 2.5 + angle / 180 * 10 persen.
    with ServoController(
        pan_pin=config.SERVO_PAN_PIN,
        tilt_pin=config.SERVO_TILT_PIN,
        min_angle=minimum,
        max_angle=maximum,
        min_pulse_ms=0.5 + minimum / 90.0,
        max_pulse_ms=0.5 + maximum / 90.0,
    ) as servo:
        print("Kedua servo di tengah: 90 derajat", flush=True)
        time.sleep(1)
        for name, set_angle in (("PAN", servo.set_pan), ("TILT", servo.set_tilt)):
            for angle in (minimum, 90.0, maximum, 90.0):
                print("{}: {:.0f} derajat".format(name, angle), flush=True)
                set_angle(angle)
                time.sleep(1)
        print("Pengujian selesai; PWM dihentikan.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nPengujian dihentikan; PWM dibersihkan.")
