
import unittest
import numpy as np

from src.vision.triangulation import Triangulator


class TestTriangulation(unittest.TestCase):

    def setUp(self):
        # Matriks Q sintetis:
        # focal length = 800 piksel
        # baseline = 0.06 meter
        self.focal_length = 800.0
        self.baseline = 0.06

        self.Q = np.array([
            [1.0, 0.0, 0.0, -320.0],
            [0.0, 1.0, 0.0, -240.0],
            [0.0, 0.0, 0.0, self.focal_length],
            [0.0, 0.0, 1.0 / self.baseline, 0.0]
        ])

        self.triangulator = Triangulator(self.Q)

    def test_calculate_depth(self):
        # Z = focal_length * baseline / disparity
        disparity = 40.0

        result = self.triangulator.reproject_point(
            320, 240, disparity
        )

        expected_z = (
            self.focal_length * self.baseline / disparity
        )

        self.assertAlmostEqual(result["Z"], expected_z, places=5)

    def test_center_point(self):
        result = self.triangulator.reproject_point(
            320, 240, 40
        )

        self.assertAlmostEqual(result["X"], 0.0, places=5)
        self.assertAlmostEqual(result["Y"], 0.0, places=5)

    def test_coordinate_is_finite(self):
        result = self.triangulator.reproject_point(
            350, 260, 40
        )

        for axis in ("X", "Y", "Z"):
            self.assertTrue(np.isfinite(result[axis]))

    def test_invalid_disparity(self):
        with self.assertRaises(ValueError):
            self.triangulator.reproject_point(320, 240, 0)

    def test_negative_disparity(self):
        with self.assertRaises(ValueError):
            self.triangulator.reproject_point(320, 240, -10)

    def test_invalid_q_shape(self):
        with self.assertRaises(ValueError):
            Triangulator(np.eye(3))


if __name__ == "__main__":
    unittest.main()
