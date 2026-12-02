
import unittest

from src.laser.coordinate_mapping import CoordinateMapper


class TestCoordinateMapping(unittest.TestCase):

    def setUp(self):
        self.mapper = CoordinateMapper()

    def test_target_at_center(self):
        result = self.mapper.map_xyz(0, 0, 1)

        self.assertAlmostEqual(result["pan"], 90.0)
        self.assertAlmostEqual(result["tilt"], 90.0)

    def test_target_on_right(self):
        result = self.mapper.map_xyz(1, 0, 1)

        self.assertGreater(result["pan"], 90.0)

    def test_target_on_left(self):
        result = self.mapper.map_xyz(-1, 0, 1)

        self.assertLess(result["pan"], 90.0)

    def test_target_above(self):
        result = self.mapper.map_xyz(0, -1, 1)

        self.assertGreater(result["tilt"], 90.0)

    def test_target_below(self):
        result = self.mapper.map_xyz(0, 1, 1)

        self.assertLess(result["tilt"], 90.0)

    def test_servo_angle_limits(self):
        result = self.mapper.map_xyz(100, -100, 1)

        self.assertGreaterEqual(result["pan"], 10.0)
        self.assertLessEqual(result["pan"], 170.0)

        self.assertGreaterEqual(result["tilt"], 10.0)
        self.assertLessEqual(result["tilt"], 170.0)

    def test_invalid_depth(self):
        with self.assertRaises(ValueError):
            self.mapper.map_xyz(0, 0, 0)

    def test_invalid_coordinate(self):
        with self.assertRaises(ValueError):
            self.mapper.map_xyz(float("nan"), 0, 1)


if __name__ == "__main__":
    unittest.main()
