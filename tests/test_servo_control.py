
import unittest

from src.laser.servo_control import ServoController


class TestServoController(unittest.TestCase):

    def setUp(self):
        self.servo = ServoController()

    def test_center_angle(self):
        duty = self.servo.angle_to_duty_cycle(90)

        self.assertAlmostEqual(duty, 7.5)

    def test_minimum_angle(self):
        duty = self.servo.angle_to_duty_cycle(10)

        self.assertAlmostEqual(duty, 5.0)

    def test_maximum_angle(self):
        duty = self.servo.angle_to_duty_cycle(170)

        self.assertAlmostEqual(duty, 10.0)

    def test_invalid_low_angle(self):
        with self.assertRaises(ValueError):
            self.servo.angle_to_duty_cycle(0)

    def test_invalid_high_angle(self):
        with self.assertRaises(ValueError):
            self.servo.angle_to_duty_cycle(180)

    def test_invalid_nan_angle(self):
        with self.assertRaises(ValueError):
            self.servo.angle_to_duty_cycle(float("nan"))

    def test_same_gpio_pin(self):
        with self.assertRaises(ValueError):
            ServoController(pan_pin=33, tilt_pin=33)

    def test_invalid_pulse_range(self):
        with self.assertRaises(ValueError):
            ServoController(
                min_pulse_ms=2.0,
                max_pulse_ms=1.0
            )


if __name__ == "__main__":
    unittest.main()
