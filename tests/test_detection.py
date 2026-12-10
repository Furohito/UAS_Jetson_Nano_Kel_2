import unittest
import cv2
import numpy as np

from src.vision.detect_color import ColorDetector


class TestColorDetection(unittest.TestCase):

    def setUp(self):
        self.detector = ColorDetector(min_area=300)

    def create_test_image(self):
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        # Membuat objek merah, hijau, dan biru (format BGR).
        cv2.rectangle(image, (50, 50), (150, 150), (0, 0, 255), -1)
        cv2.rectangle(image, (250, 50), (350, 150), (0, 255, 0), -1)
        cv2.rectangle(image, (450, 50), (550, 150), (255, 0, 0), -1)

        return image

    def test_detect_three_colors(self):
        image = self.create_test_image()
        detections = self.detector.detect(image)

        detected_colors = set(
            detection["color"] for detection in detections
        )

        self.assertIn("RED", detected_colors)
        self.assertIn("GREEN", detected_colors)
        self.assertIn("BLUE", detected_colors)

    def test_detection_coordinates(self):
        image = self.create_test_image()
        detections = self.detector.detect(image)

        for detection in detections:
            x, y, w, h = detection["bbox"]
            cx, cy = detection["centroid"]

            self.assertGreater(w, 0)
            self.assertGreater(h, 0)
            self.assertGreaterEqual(cx, x)
            self.assertGreaterEqual(cy, y)

    def test_filter_selected_color(self):
        detections = self.detector.detect(self.create_test_image(), color="BLUE")
        self.assertEqual([item["color"] for item in detections], ["BLUE"])

    def test_empty_image(self):
        image = np.zeros((480, 640, 3), dtype=np.uint8)
        detections = self.detector.detect(image)

        self.assertEqual(len(detections), 0)

    def test_none_frame(self):
        detections = self.detector.detect(None)

        self.assertEqual(len(detections), 0)


if __name__ == "__main__":
    unittest.main()
