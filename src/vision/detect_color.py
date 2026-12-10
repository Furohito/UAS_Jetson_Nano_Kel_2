
"""
Color Detection menggunakan HSV dan OpenCV.
Kompatibel dengan Python 3.6+ dan OpenCV 3/4.
"""

import cv2
import numpy as np

from src.config import HSV_RANGES, MIN_CONTOUR_AREA


class ColorDetector:

    def __init__(self, min_area=None):
        self.min_area = (
            MIN_CONTOUR_AREA if min_area is None else min_area
        )

        # Kernel untuk membersihkan noise pada mask.
        self.kernel = np.ones((5, 5), np.uint8)

    def detect(self, frame, color=None):
        """
        Mendeteksi objek merah, hijau, dan biru.

        Args:
            frame: gambar BGR dari OpenCV.

        Returns:
            list: daftar objek yang terdeteksi.
        """

        if frame is None or frame.size == 0:
            return []

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        detections = []

        for color_name, ranges in HSV_RANGES.items():
            if color is not None and color_name != color:
                continue

            # Mask awal untuk warna yang sedang diperiksa.
            combined_mask = np.zeros(
                frame.shape[:2],
                dtype=np.uint8
            )

            for lower, upper in ranges:

                lower = np.array(lower, dtype=np.uint8)
                upper = np.array(upper, dtype=np.uint8)

                mask = cv2.inRange(
                    hsv,
                    lower,
                    upper
                )

                combined_mask = cv2.bitwise_or(
                    combined_mask,
                    mask
                )

            # Mengurangi noise dan menutup celah kecil.
            combined_mask = cv2.morphologyEx(
                combined_mask,
                cv2.MORPH_OPEN,
                self.kernel
            )

            combined_mask = cv2.morphologyEx(
                combined_mask,
                cv2.MORPH_CLOSE,
                self.kernel
            )

            # Kompatibilitas OpenCV 3 dan OpenCV 4.
            contour_result = cv2.findContours(
                combined_mask.copy(),
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )

            contours = contour_result[-2]

            for contour in contours:

                area = cv2.contourArea(contour)

                if area < self.min_area:
                    continue

                x, y, w, h = cv2.boundingRect(contour)

                # Titik tengah bounding box.
                center_x = x + (w // 2)
                center_y = y + (h // 2)

                detection = {
                    "color": color_name,
                    "bbox": (x, y, w, h),
                    "centroid": (center_x, center_y),
                    "area": float(area),
                    "contour": contour,
                    "mask": combined_mask
                }

                detections.append(detection)

        return detections

    def draw_detections(self, frame, detections):
        """
        Menggambar bounding box dan label pada gambar.
        Menghasilkan gambar baru agar frame asli tidak berubah.
        """

        output = frame.copy()

        draw_colors = {
            "RED": (0, 0, 255),
            "GREEN": (0, 255, 0),
            "BLUE": (255, 0, 0)
        }

        for detection in detections:

            x, y, w, h = detection["bbox"]
            cx, cy = detection["centroid"]
            color_name = detection["color"]

            color = draw_colors.get(
                color_name,
                (255, 255, 255)
            )

            cv2.rectangle(
                output,
                (x, y),
                (x + w, y + h),
                color,
                2
            )

            cv2.circle(
                output,
                (cx, cy),
                5,
                color,
                -1
            )

            label = "{} ({}, {})".format(
                color_name,
                cx,
                cy
            )

            cv2.putText(
                output,
                label,
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

        return output
