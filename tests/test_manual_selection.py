import unittest
from unittest.mock import Mock

import cv2
import numpy as np

from src.main import StereoView


class ManualSelectionTests(unittest.TestCase):
    def setUp(self):
        self.view = StereoView()
        self.view.detector = Mock()
        self.view.tracking_detector = Mock()
        self.frame = np.zeros((100, 100, 3), dtype=np.uint8)
        self.view.tracking_detector.detect.return_value = [
            {"color": "RED", "area": 100, "bbox": (0, 0, 10, 10), "centroid": (5, 5)},
            {"color": "BLUE", "area": 200, "bbox": (0, 0, 15, 15), "centroid": (7, 7)},
            {"color": "RED", "area": 300, "bbox": (0, 0, 20, 20), "centroid": (10, 10)},
        ]

    def test_waits_for_selection(self):
        self.assertIsNone(self.view.selected_target(None))
        self.view.tracking_detector.detect.assert_not_called()

    def test_only_selected_color(self):
        self.view.tracker.state = "LOCKED"
        self.view.color = "RED"
        target = self.view.selected_target(self.frame)
        self.assertEqual(target["area"], 1200)
        self.assertEqual(target["centroid"], (20, 20))
        self.assertEqual(target["bbox"], (0, 0, 40, 40))

    def test_reset_waits_again(self):
        self.view.tracker.state = "LOCKED"
        self.view.color = "RED"
        self.view.mouse(cv2.EVENT_RBUTTONDOWN, 0, 0, 0, None)
        self.assertIsNone(self.view.selected_target(None))
        self.assertEqual(self.view.color, "-")

    def test_save_button_does_not_change_selection(self):
        self.view.gray = np.zeros((100, 100), dtype=np.uint8)
        self.view.size = (640, 360)
        self.view.color = "RED"
        self.view.tracker.select_object = Mock()
        self.view.mouse(cv2.EVENT_LBUTTONDOWN, 500, 330, 0, None)
        self.assertTrue(self.view.save_requested)
        self.assertEqual(self.view.color, "RED")
        self.view.tracker.select_object.assert_not_called()

    def test_failed_click_clears_previous_color(self):
        self.view.color = "RED"
        self.view.gray = np.zeros((100, 100), dtype=np.uint8)
        self.view.left = np.zeros((100, 100, 3), dtype=np.uint8)
        self.view.size = (100, 100)
        self.view.tracker.select_object = Mock(return_value=False)
        self.view.mouse(cv2.EVENT_LBUTTONDOWN, 50, 50, 0, None)
        self.assertEqual(self.view.color, "-")
        self.assertIsNone(self.view.selected_target(None))

    def test_one_color_detection_per_tracking_frame(self):
        self.view.tracker.state = "LOCKED"
        self.view.color = "RED"
        box, target = self.view.update_tracking(None, self.frame)
        self.assertEqual(box, target["bbox"])
        self.assertEqual(self.view.tracking_detector.detect.call_count, 1)
        self.assertEqual(self.view.tracking_detector.detect.call_args[1]["color"], "RED")

    def test_color_loss_and_reacquisition(self):
        self.view.tracker.state = "LOCKED"
        self.view.color = "RED"
        self.view.tracking_detector.detect.return_value = []
        previous = self.view.tracker.generation
        self.assertEqual(self.view.update_tracking(None, self.frame), (None, None))
        self.assertEqual(self.view.tracker.generation, previous + 1)
        self.view.tracking_detector.detect.return_value = [
            {"color": "RED", "area": 100, "bbox": (0, 0, 10, 10), "centroid": (5, 5)}]
        box, target = self.view.update_tracking(None, self.frame)
        self.assertEqual(box, target["bbox"])
        self.assertEqual(self.view.tracker.state, "LOCKED")


if __name__ == "__main__":
    unittest.main()
