
"""
Stereo depth estimation menggunakan OpenCV StereoSGBM.
Kompatibel dengan Python 3.6+.

Input:
    - Citra kamera kiri (BGR)
    - Citra kamera kanan (BGR)

Output:
    - Citra rectified kiri dan kanan
    - Disparity map (piksel)
    - Depth map (meter)
    - Koordinat 3D setiap piksel (meter)
"""

from pathlib import Path

import cv2
import numpy as np

from src.config import (
    CALIBRATION_FILE,
    IMAGE_WIDTH,
    IMAGE_HEIGHT
)


class StereoDepthEstimator:

    def __init__(
        self,
        calibration_file=None,
        num_disparities=128,
        block_size=5
    ):
        self.calibration_file = Path(
            calibration_file or CALIBRATION_FILE
        )

        self.image_size = (IMAGE_WIDTH, IMAGE_HEIGHT)

        if num_disparities <= 0 or num_disparities % 16 != 0:
            raise ValueError(
                "num_disparities harus positif dan kelipatan 16."
            )

        if block_size < 3 or block_size % 2 == 0:
            raise ValueError(
                "block_size harus ganjil dan minimal 3."
            )

        self.num_disparities = num_disparities
        self.block_size = block_size

        self._load_calibration()
        self._create_matcher()

    def _load_calibration(self):
        """Memuat rectification maps dan matriks Q dari NPZ."""

        if not self.calibration_file.exists():
            raise FileNotFoundError(
                "File kalibrasi tidak ditemukan: {}".format(
                    self.calibration_file
                )
            )

        required_keys = [
            "mapLx", "mapLy",
            "mapRx", "mapRy",
            "Q"
        ]

        with np.load(
            str(self.calibration_file),
            allow_pickle=False
        ) as data:

            for key in required_keys:
                if key not in data:
                    raise KeyError(
                        "Parameter {} tidak ditemukan.".format(key)
                    )

            self.map_left_x = data["mapLx"]
            self.map_left_y = data["mapLy"]
            self.map_right_x = data["mapRx"]
            self.map_right_y = data["mapRy"]
            self.Q = data["Q"].astype(np.float64)

        if self.Q.shape != (4, 4):
            raise ValueError("Matriks Q harus berukuran 4x4.")

        expected_shape = (
            IMAGE_HEIGHT,
            IMAGE_WIDTH
        )

        maps = [
            self.map_left_x,
            self.map_left_y,
            self.map_right_x,
            self.map_right_y
        ]

        for rectification_map in maps:
            if rectification_map.shape != expected_shape:
                raise ValueError(
                    "Ukuran rectification map tidak sesuai "
                    "dengan konfigurasi gambar."
                )

    def _create_matcher(self):
        """Membuat StereoSGBM matcher."""

        channels = 1
        window_size = self.block_size

        self.matcher = cv2.StereoSGBM_create(
            minDisparity=0,
            numDisparities=self.num_disparities,
            blockSize=window_size,
            P1=8 * channels * window_size ** 2,
            P2=32 * channels * window_size ** 2,
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=100,
            speckleRange=2,
            mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
        )

    def rectify(self, left_image, right_image):
        """Melakukan rectification pada kedua citra."""

        if left_image is None or right_image is None:
            raise ValueError("Citra kiri dan kanan tidak boleh None.")

        if left_image.shape != right_image.shape:
            raise ValueError(
                "Ukuran citra kiri dan kanan harus sama."
            )

        if left_image.ndim != 3 or left_image.shape[2] != 3:
            raise ValueError("Citra harus berformat BGR.")

        height, width = left_image.shape[:2]

        if (width, height) != self.image_size:
            raise ValueError(
                "Ukuran citra harus {}x{}.".format(
                    IMAGE_WIDTH,
                    IMAGE_HEIGHT
                )
            )

        left_rectified = cv2.remap(
            left_image,
            self.map_left_x,
            self.map_left_y,
            cv2.INTER_LINEAR
        )

        right_rectified = cv2.remap(
            right_image,
            self.map_right_x,
            self.map_right_y,
            cv2.INTER_LINEAR
        )

        return left_rectified, right_rectified

    def compute(self, left_image, right_image):
        """
        Menghitung disparity dan depth dari pasangan citra stereo.

        Return dictionary:
            left_rectified
            right_rectified
            disparity
            depth_map
            points_3d
            valid_mask
        """

        left_rectified, right_rectified = self.rectify(
            left_image,
            right_image
        )

        left_gray = cv2.cvtColor(
            left_rectified,
            cv2.COLOR_BGR2GRAY
        )

        right_gray = cv2.cvtColor(
            right_rectified,
            cv2.COLOR_BGR2GRAY
        )

        # OpenCV menghasilkan disparity dalam skala fixed-point /16.
        disparity = self.matcher.compute(
            left_gray,
            right_gray
        ).astype(np.float32) / 16.0

        # Mengubah disparity menjadi koordinat 3D.
        points_3d = cv2.reprojectImageTo3D(
            disparity,
            self.Q
        )

        depth_map = points_3d[:, :, 2].copy()

        valid_mask = (
            (disparity > 0) &
            np.isfinite(depth_map) &
            (depth_map > 0)
        )

        # Nilai invalid dibuat NaN agar tidak ikut dihitung.
        depth_map[~valid_mask] = np.nan

        return {
            "left_rectified": left_rectified,
            "right_rectified": right_rectified,
            "disparity": disparity,
            "depth_map": depth_map,
            "points_3d": points_3d,
            "valid_mask": valid_mask
        }

    def estimate_region(self, result, bbox):
        """
        Menghitung median koordinat 3D pada suatu bounding box.

        bbox = (x, y, width, height)

        Return:
            Dictionary X, Y, Z dalam meter.
            None jika tidak ditemukan depth yang valid.
        """

        x, y, width, height = bbox

        if width <= 0 or height <= 0:
            raise ValueError("Ukuran bounding box tidak valid.")

        depth_map = result["depth_map"]
        points_3d = result["points_3d"]
        valid_mask = result["valid_mask"]

        image_height, image_width = depth_map.shape

        x1 = max(0, int(x))
        y1 = max(0, int(y))
        x2 = min(image_width, int(x + width))
        y2 = min(image_height, int(y + height))

        if x1 >= x2 or y1 >= y2:
            return None

        roi_valid = valid_mask[y1:y2, x1:x2]

        if not np.any(roi_valid):
            return None

        roi_points = points_3d[y1:y2, x1:x2]
        valid_points = roi_points[roi_valid]

        valid_points = valid_points[
            np.all(np.isfinite(valid_points), axis=1)
        ]

        if len(valid_points) == 0:
            return None

        median_xyz = np.median(valid_points, axis=0)

        return {
            "X": float(median_xyz[0]),
            "Y": float(median_xyz[1]),
            "Z": float(median_xyz[2])
        }

    @staticmethod
    def create_disparity_visualization(disparity):
        """Membuat disparity map berwarna untuk visualisasi."""

        valid = np.isfinite(disparity) & (disparity > 0)

        visualization = np.zeros(
            disparity.shape,
            dtype=np.uint8
        )

        if not np.any(valid):
            return cv2.applyColorMap(
                visualization,
                cv2.COLORMAP_JET
            )

        values = disparity[valid]

        minimum = float(np.min(values))
        maximum = float(np.max(values))

        if maximum <= minimum:
            visualization[valid] = 255
        else:
            normalized = (
                (disparity[valid] - minimum) /
                (maximum - minimum) * 255.0
            )

            visualization[valid] = normalized.astype(
                np.uint8
            )

        return cv2.applyColorMap(
            visualization,
            cv2.COLORMAP_JET
        )
