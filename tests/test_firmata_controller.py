import unittest
from unittest.mock import patch

from src.communication.firmata_controller import FirmataController


class Pin:
    def __init__(self):
        self.values = []

    def write(self, value):
        self.values.append(value)


class Board:
    def __init__(self, port, baudrate):
        self.port, self.baudrate = port, baudrate
        self.pins = {}
        self.closed = False

    def get_pin(self, name):
        self.pins[name] = Pin()
        return self.pins[name]

    def exit(self):
        self.closed = True


class TestFirmataController(unittest.TestCase):
    def setUp(self):
        self.step_patch = patch("src.config.FIRMATA_MAX_STEP_DEG", 2.0)
        self.step_patch.start()
        self.speed_patch = patch("src.config.SERVO_SPEED_DEG_PER_S", 2.0 / 0.03)
        self.speed_patch.start()
        self.sleeps = []
        self.controller = FirmataController(board_factory=Board, clock=lambda: 10,
                                            sleeper=self.sleeps.append)
        self.controller.initialize()
        self.startup_pan = self.controller.pan_pin.values[:]
        self.startup_tilt = self.controller.tilt_pin.values[:]
        self.controller.pan_pin.values.clear()
        self.controller.tilt_pin.values.clear()
        self.controller.mapper.pan_direction = 1

    def tearDown(self):
        self.controller.close()
        self.step_patch.stop()
        self.speed_patch.stop()

    def test_uncalibrated_setting_prevents_movement(self):
        with patch("src.config.POINTER_CALIBRATED", False):
            self.controller.update({"X": 0.1, "Y": 0, "Z": 0.5})
        self.assertEqual(self.controller.pan_pin.values, [])
        self.assertEqual(self.controller.laser_pin.values[-1], 1)

    def test_default_uses_approximate_zero_offset(self):
        from src import config
        self.assertTrue(config.POINTER_CALIBRATED)
        self.assertEqual(config.POINTER_OFFSET_M, (0.0, 0.0, 0.0))

    def test_valid_xyz_moves_gradually_and_missing_depth_stops(self):
        with patch("src.config.POINTER_CALIBRATED", True):
            self.controller.update({"X": 0.1, "Y": 0, "Z": 0.5})
            self.assertEqual(self.controller.pan_pin.values, [92.0])
            self.controller.update(None)
        self.assertEqual(self.controller.pan_pin.values, [92.0])
        self.assertEqual(self.controller.laser_pin.values[-1], 1)

    def test_outside_limits_does_not_move(self):
        with patch("src.config.POINTER_CALIBRATED", True):
            self.controller.update({"X": 1, "Y": 0, "Z": 0.5})
        self.assertEqual(self.controller.pan_pin.values, [])
        self.assertEqual(self.controller.status, "Target di luar batas servo")

    def test_offset_changes_target_angle(self):
        with patch("src.config.POINTER_CALIBRATED", True), \
                patch("src.config.POINTER_OFFSET_M", (0.1, 0, 0)):
            self.controller.update({"X": 0.1, "Y": 0, "Z": 0.5})
        self.assertEqual(self.controller.pan_pin.values, [90.0])

    def test_2d_fallback_direction_and_step_limit(self):
        self.controller.update_2d((1279, 0), 1280, 720)
        self.assertEqual(self.controller.pan_pin.values[-1], 92.0)
        self.assertEqual(self.controller.tilt_pin.values[-1], 92.0)
        self.assertIn("2D", self.controller.status)

    def test_2d_invalid_or_lost_does_not_move(self):
        self.controller.update_2d((float("nan"), 0), 1280, 720)
        self.controller.update(None)
        self.assertEqual(self.controller.pan_pin.values, [])

    def test_2d_direction_can_be_reversed(self):
        self.controller.mapper.pan_direction = -1
        self.controller.update_2d((1279, 360), 1280, 720)
        self.assertEqual(self.controller.pan_pin.values[-1], 88.0)

    def test_switch_2d_to_3d_respects_same_step_limit(self):
        now = [10.0]
        self.controller.clock = lambda: now[0]
        self.controller.update_2d((1279, 360), 1280, 720)
        now[0] += 1
        self.controller.update({"X": -0.1, "Y": 0, "Z": 0.5})
        self.assertEqual(self.controller.pan_pin.values, [92.0, 90.0])
        self.assertIn("3D", self.controller.status)

    def test_laser_stays_on_for_invalid_and_missing_target(self):
        with patch("src.config.POINTER_CALIBRATED", True):
            self.controller.update({"X": float("nan"), "Y": 0, "Z": 0.5})
            self.controller.update(None)
        self.assertEqual(self.controller.laser_pin.values[-1], 1)

    def test_laser_off_at_normal_close(self):
        laser = self.controller.laser_pin
        self.controller.close()
        self.assertEqual(laser.values[-1], 0)

    def test_laser_can_be_disabled(self):
        with patch("src.config.ENABLE_LASER", False):
            controller = FirmataController(board_factory=Board, sleeper=lambda _: None).initialize()
            self.assertEqual(controller.laser_pin.values, [0])
            controller.close()

    def test_startup_centers_both_servos(self):
        self.assertEqual(self.startup_pan, [90.0])
        self.assertEqual(self.startup_tilt, [90.0])
        self.assertEqual(len(self.sleeps), 1)

    def test_normal_close_turns_laser_off_and_centers(self):
        self.controller.update_2d((1279, 0), 1280, 720)
        pan, tilt, laser = (self.controller.pan_pin, self.controller.tilt_pin,
                            self.controller.laser_pin)
        board = self.controller.board
        self.controller.close()
        self.assertEqual((pan.values[-1], tilt.values[-1]), (90.0, 90.0))
        self.assertEqual(laser.values[-1], 0)
        self.assertTrue(board.closed)
        self.assertEqual(len(self.sleeps), 2)

    def test_disconnect_close_does_not_try_to_center(self):
        pan = self.controller.pan_pin
        self.controller.close(center=False)
        self.assertEqual(pan.values, [])

    def test_step_scales_with_elapsed_time_and_caps_after_stall(self):
        now = [10.0]
        self.controller.clock = lambda: now[0]
        with patch("src.config.SERVO_SPEED_DEG_PER_S", 20.0), \
                patch("src.config.FIRMATA_MAX_STEP_DEG", 8.0):
            self.controller.update_2d((1279, 360), 1280, 720)
            first = self.controller.pan
            now[0] += 0.05
            self.controller.update_2d((1279, 360), 1280, 720)
            second = self.controller.pan
            now[0] += 2.0
            self.controller.update_2d((1279, 360), 1280, 720)
        self.assertAlmostEqual(first, 90.6)
        self.assertAlmostEqual(second - first, 1.0)
        self.assertAlmostEqual(self.controller.pan - second, 2.0)


if __name__ == "__main__":
    unittest.main()
