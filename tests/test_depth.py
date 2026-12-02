
import unittest
import numpy as np

from src.vision.measure_depth import StereoDepthEstimator
from src.config import IMAGE_WIDTH, IMAGE_HEIGHT


class TestDepthEstimation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.estimator = StereoDepthEstimator()

    def test_calibration_loaded(self):
        self.assertEqual(
            self.estimator.Q.shape,
            (4, 4)
        )

    def test_rectification_output_shape(self):
        left = np.zeros(
            (IMAGE_HEIGHT, IMAGE_WIDTH, 3),
            dtype=np.uint8
        )

        right = np.zeros_like(left)

        left_rect, right_rect = self.estimator.rectify(
            left, right
        )

        self.assertEqual(left_rect.shape, left.shape)
        self.assertEqual(right_rect.shape, right.shape)

    def test_compute_output_shapes(self):
        left = np.zeros(
            (IMAGE_HEIGHT, IMAGE_WIDTH, 3),
            dtype=np.uint8
        )

        right = np.zeros_like(left)

        result = self.estimator.compute(left, right)

        expected_shape = (IMAGE_HEIGHT, IMAGE_WIDTH)

        self.assertEqual(
            result["disparity"].shape,
            expected_shape
        )

        self.assertEqual(
            result["depth_map"].shape,
            expected_shape
        )

        self.assertEqual(
            result["valid_mask"].shape,
            expected_shape
        )

        self.assertEqual(
            result["points_3d"].shape,
            (IMAGE_HEIGHT, IMAGE_WIDTH, 3)
        )

    def test_invalid_image_size(self):
        left = np.zeros((480, 640, 3), dtype=np.uint8)
        right = np.zeros_like(left)

        with self.assertRaises(ValueError):
            self.estimator.rectify(left, right)

    def test_none_image(self):
        with self.assertRaises(ValueError):
            self.estimator.rectify(None, None)

    def test_invalid_num_disparities(self):
        with self.assertRaises(ValueError):
            StereoDepthEstimator(num_disparities=30)

    def test_invalid_block_size(self):
        with self.assertRaises(ValueError):
            StereoDepthEstimator(block_size=4)


if __name__ == "__main__":
    unittest.main()
