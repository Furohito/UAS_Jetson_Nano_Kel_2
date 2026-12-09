"""Uji sintetis, bukan pengganti pengujian kamera fisik."""
import unittest
import cv2
import numpy as np

from src.main import measure
from src.vision.measure_depth import StereoDepthEstimator
from src.vision.object_tracker import ObjectTracker


class StereoMeasurementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.estimator = StereoDepthEstimator()

    def image(self, x=640, y=300):
        frame = np.zeros((720, 1280, 3), np.uint8)
        frame[y:y+100, x:x+100, 2] = 255
        return frame

    def test_solid_target_distances(self):
        left = self.image()
        for disparity in (82, 160, 260):
            right = self.image(640-disparity)
            xyz, method = measure(self.estimator, left, right, (640, 300, 100, 100), "RED")
            expected = self.estimator.triangulator.reproject_point(690, 350, disparity)
            self.assertAlmostEqual(xyz["Z"], expected["Z"], places=5)
            self.assertIn("siluet", method)

    def test_missing_and_ambiguous_target(self):
        left = self.image()
        xyz, _ = measure(self.estimator, left, np.zeros_like(left), (640, 300, 100, 100), "RED")
        self.assertIsNone(xyz)
        right = self.image(400)
        right[300:400, 545:645, 2] = 255
        xyz, reason = measure(self.estimator, left, right, (640, 300, 100, 100), "RED")
        self.assertIsNone(xyz)
        self.assertIn("ambigu", reason)

    def test_select_solid_and_loss(self):
        frame = self.image()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        tracker = ObjectTracker()
        self.assertTrue(tracker.select_object(gray, 690, 350, frame))
        self.assertEqual(tracker.color, "RED")
        self.assertIsNotNone(tracker.update(gray, frame))
        self.assertIsNone(tracker.update(gray, np.zeros_like(frame)))
        self.assertEqual(tracker.state, "LOST")

    def test_textured_sgbm_and_invalid(self):
        rng = np.random.RandomState(10)
        gray = rng.randint(0, 255, (720, 1280), dtype=np.uint8)
        left = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        right = np.roll(left, -160, axis=1)
        xyz, method = measure(self.estimator, left, right, (600, 280, 120, 120))
        self.assertIn("SGBM", method)
        self.assertAlmostEqual(xyz["Z"], 0.495, places=2)
        xyz, _ = measure(self.estimator, left, left, (600, 280, 120, 120))
        self.assertIsNone(xyz)


if __name__ == "__main__":
    unittest.main()
