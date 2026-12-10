import unittest
from unittest.mock import Mock

from src.main import TargetSmoother, update_actuator, save_test_snapshot


class TrackingModeTests(unittest.TestCase):
    def setUp(self):
        self.arduino = Mock()
        self.target = {"centroid": (100, 200)}
        self.smoother = TargetSmoother(0.5)

    def test_target_uses_2d(self):
        update_actuator(self.arduino, self.target, 1280, 720, self.smoother)
        self.arduino.update_2d.assert_called_once_with((100, 200), 1280, 720)
        self.arduino.update.assert_not_called()

    def test_filter_smooths_changes(self):
        update_actuator(self.arduino, self.target, 1280, 720, self.smoother)
        update_actuator(self.arduino, {"centroid": (200, 300)}, 1280, 720, self.smoother)
        self.arduino.update_2d.assert_called_with((150.0, 250.0), 1280, 720)

    def test_missing_target_stops_and_resets_filter(self):
        update_actuator(self.arduino, self.target, 1280, 720, self.smoother)
        update_actuator(self.arduino, None, 1280, 720, self.smoother)
        self.arduino.update.assert_called_once_with(None)
        update_actuator(self.arduino, {"centroid": (200, 300)}, 1280, 720, self.smoother)
        self.arduino.update_2d.assert_called_with((200, 300), 1280, 720)

    def test_save_requires_detected_target(self):
        recorder = Mock()
        self.assertFalse(save_test_snapshot(recorder, None, "RED", None, None,
                                            None, "depth unavailable"))
        recorder.save_snapshot.assert_not_called()
        self.assertIn("tidak terdeteksi", recorder.status)

    def test_save_detected_target_without_depth(self):
        recorder = Mock()
        recorder.save_snapshot.return_value = True
        self.assertTrue(save_test_snapshot(recorder, {"color": "RED"}, "RED",
                                          None, None, None, "depth unavailable"))
        snapshot = recorder.save_snapshot.call_args[0][0]
        self.assertEqual(snapshot["target"], "RED")
        self.assertEqual(snapshot["status_depth"], "tidak_valid")


if __name__ == "__main__":
    unittest.main()
