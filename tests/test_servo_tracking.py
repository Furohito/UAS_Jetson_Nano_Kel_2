import unittest
from unittest.mock import Mock

from src.laser.servo_tracking import ServoTracker


class TestServoTracking(unittest.TestCase):
    def setUp(self):
        self.servo = Mock(min_angle=45.0, max_angle=135.0)
        self.tracker = ServoTracker(self.servo)

    def test_center_and_missing_target_do_not_move(self):
        self.tracker.update((45, 45, 10, 10), 100, 100, 1.0)
        self.tracker.update(None, 100, 100, 2.0)
        self.servo.move.assert_not_called()

    def test_target_moves_and_interval_limits_updates(self):
        self.tracker.update((80, 80, 10, 10), 100, 100, 1.0)
        pan, tilt = self.servo.move.call_args[0]
        self.assertGreater(pan, 90)
        self.assertGreater(tilt, 90)
        self.tracker.update((80, 80, 10, 10), 100, 100, 1.01)
        self.assertEqual(self.servo.move.call_count, 1)

    def test_angles_are_clamped(self):
        self.tracker.pan = self.tracker.tilt = 134.9
        self.tracker.update((90, 90, 10, 10), 100, 100, 1.0)
        self.servo.move.assert_called_once_with(135.0, 135.0)


if __name__ == "__main__":
    unittest.main()
