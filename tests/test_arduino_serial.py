import unittest
from unittest.mock import Mock, MagicMock, patch

from src.communication.arduino_serial import ArduinoController


class ArduinoSerialTests(unittest.TestCase):
    def setUp(self):
        self.now = 10.0
        self.controller = ArduinoController(width=1280, height=720,
                                            clock=lambda: self.now)
        self.serial = Mock()
        self.serial.write.side_effect = lambda data: len(data)
        self.controller.connection = self.serial

    def test_track_format_and_bounds(self):
        self.controller.track(850, 220)
        self.serial.write.assert_called_once_with(b"TRACK,850,220\n")
        for x, y in [(-1, 0), (1280, 1), (0, 720), (0, -1)]:
            with self.assertRaises(ValueError):
                self.controller.track(x, y)

    def test_target_lost_sends_stop_once(self):
        self.controller.update((30, 40))
        self.controller.update(None)
        self.controller.update(None)
        self.assertEqual([c[0][0] for c in self.serial.write.call_args_list],
                         [b"TRACK,30,40\n", b"STOP\n"])

    def test_rate_limit_sends_latest(self):
        self.controller.update((1, 2))
        self.now += 0.02
        self.controller.update((3, 4))
        self.now += 0.1
        self.controller.update((5, 6))
        self.assertEqual([c[0][0] for c in self.serial.write.call_args_list],
                         [b"TRACK,1,2\n", b"TRACK,5,6\n"])

    def test_serial_failure_is_contained(self):
        self.serial.write.side_effect = IOError("disconnected")
        self.controller.update((1, 2))
        self.controller.update((1, 2))
        self.assertIsNone(self.controller.connection)
        self.serial.close.assert_called_once()

    def test_reset_wait_and_shutdown(self):
        self.controller.ready_at = 12
        self.controller.update((1, 2))
        self.serial.write.assert_not_called()
        self.now = 12
        self.controller.update((1, 2))
        self.controller.close()
        self.assertEqual([c[0][0] for c in self.serial.write.call_args_list],
                         [b"TRACK,1,2\n", b"STOP\n", b"LASER,0\n"])
        self.serial.close.assert_called_once()

    def test_main_cleanup_on_run_error(self):
        import sys
        import types
        from src import main
        camera_module = types.ModuleType("src.vision.stereo_camera")
        camera_module.StereoCamera = MagicMock()
        camera = camera_module.StereoCamera.return_value
        arduino = MagicMock()
        with patch.dict(sys.modules, {"src.vision.stereo_camera": camera_module}), \
                patch.object(main, "StereoDepthEstimator"), \
                patch.object(main, "FirmataController", return_value=arduino), \
                patch.object(main, "run", side_effect=RuntimeError("camera")), \
                patch.object(main.cv2, "destroyAllWindows"):
            with self.assertRaises(RuntimeError):
                main.main()
        arduino.__exit__.assert_called_once()
        camera.__exit__.assert_called_once()
