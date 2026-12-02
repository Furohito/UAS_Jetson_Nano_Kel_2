
import unittest

from src.vision.stereo_camera import StereoCamera


class TestStereoCamera(unittest.TestCase):

    def setUp(self):
        self.camera = StereoCamera()

    def test_default_configuration(self):
        self.assertEqual(self.camera.width, 1280)
        self.assertEqual(self.camera.height, 720)
        self.assertEqual(self.camera.framerate, 30)

    def test_sensor_ids(self):
        self.assertEqual(self.camera.left_sensor_id, 0)
        self.assertEqual(self.camera.right_sensor_id, 1)

    def test_gstreamer_pipeline(self):
        left_pipeline = self.camera._gstreamer_pipeline(0)
        right_pipeline = self.camera._gstreamer_pipeline(1)

        self.assertIn("sensor-id=0", left_pipeline)
        self.assertIn("sensor-id=1", right_pipeline)
        self.assertIn("nvarguscamerasrc", left_pipeline)
        self.assertIn("appsink", left_pipeline)

    def test_release_without_opening(self):
        self.camera.release()

        self.assertFalse(self.camera.is_opened)
        self.assertIsNone(self.camera.left_camera)
        self.assertIsNone(self.camera.right_camera)


if __name__ == "__main__":
    unittest.main()
