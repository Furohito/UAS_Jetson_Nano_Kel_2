
import unittest
import cv2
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

    def test_individual_rectification_matches_pair(self):
        rng = np.random.RandomState(42)
        left = rng.randint(0, 256, (IMAGE_HEIGHT, IMAGE_WIDTH, 3), dtype=np.uint8)
        right = rng.randint(0, 256, (IMAGE_HEIGHT, IMAGE_WIDTH, 3), dtype=np.uint8)
        pair_left, pair_right = self.estimator.rectify(left, right)
        np.testing.assert_array_equal(pair_left, self.estimator.rectify_left(left))
        np.testing.assert_array_equal(pair_right, self.estimator.rectify_right(right))
        np.testing.assert_array_equal(pair_left, cv2.remap(
            left, self.estimator.map_left_x, self.estimator.map_left_y, cv2.INTER_LINEAR))
        np.testing.assert_array_equal(pair_right, cv2.remap(
            right, self.estimator.map_right_x, self.estimator.map_right_y, cv2.INTER_LINEAR))

    def test_individual_rectification_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            self.estimator.rectify_left(None)
        with self.assertRaises(ValueError):
            self.estimator.rectify_right(np.zeros((10, 10, 3), dtype=np.uint8))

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
