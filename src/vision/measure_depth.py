
"""
Stereo depth estimation untuk UAS AI for Robotics.

Input:
    - Citra kamera kiri (BGR)
    - Citra kamera kanan (BGR)

Output:
    - Citra rectified kiri dan kanan
    - Disparity map (piksel)
    - Depth map (meter)
    - Koordinat XYZ setiap piksel (meter)

Target pengukuran: 30-100 cm.
Kompatibel dengan Python 3.6+.
"""

from pathlib import Path

import cv2
import numpy as np
from src.vision.detect_color import ColorDetector
from src.vision.triangulation import Triangulator

from src.config import (
    MIN_DEPTH_M, MAX_DEPTH_M, SGBM_BLOCK_SIZE, SGBM_OPTIONS, HSV_RANGES,
    CALIBRATION_FILE,
    IMAGE_WIDTH,
    IMAGE_HEIGHT
)


class StereoDepthEstimator:

    def __init__(
        self,
        calibration_file=None,
        num_disparities=None,
<<<<<<< HEAD
        block_size=SGBM_BLOCK_SIZE,
        min_depth_m=MIN_DEPTH_M,
        max_depth_m=MAX_DEPTH_M
=======
        block_size=5,
        min_depth_m=0.30,
        max_depth_m=1.00
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
    ):
        self.calibration_file = Path(
            calibration_file or CALIBRATION_FILE
        )

        self.image_size = (IMAGE_WIDTH, IMAGE_HEIGHT)

        self.min_depth_m = float(min_depth_m)
        self.max_depth_m = float(max_depth_m)

        if self.min_depth_m <= 0:
            raise ValueError("min_depth_m harus lebih besar dari 0.")

        if self.max_depth_m <= self.min_depth_m:
            raise ValueError("max_depth_m harus lebih besar dari min_depth_m.")

        if block_size < 3 or block_size % 2 == 0:
            raise ValueError(
                "block_size harus ganjil dan minimal 3."
            )

        if num_disparities is not None:
            if num_disparities <= 0 or num_disparities % 16 != 0:
                raise ValueError(
                    "num_disparities harus positif dan kelipatan 16."
                )

        self.block_size = block_size
        self.requested_num_disparities = num_disparities

        self._load_calibration()
<<<<<<< HEAD
        self.color_detector = ColorDetector()
        self.triangulator = Triangulator(self.Q)
=======
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
        self._configure_disparity_range()
        self._create_matcher()
        self.gpu_maps = None

    def enable_cuda_rectification(self):
        """Unggah peta sekali; build tanpa binding remap tetap memakai CPU."""
        try:
            count = cv2.cuda.getCudaEnabledDeviceCount()
            print("[OpenCV] {} | CUDA devices: {}".format(cv2.__version__, count))
            if count > 0 and hasattr(cv2.cuda, "remap"):
                maps = []
                for image_map in (self.map_left_x, self.map_left_y,
                                  self.map_right_x, self.map_right_y):
                    gpu_map = cv2.cuda_GpuMat()
                    gpu_map.upload(image_map)
                    maps.append(gpu_map)
                self.gpu_maps = maps
        except (AttributeError, TypeError, cv2.error) as error:
            print("[CUDA] CPU fallback:", error)

    def _load_calibration(self):
        """Memuat rectification maps dan matriks Q."""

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

            if "image_size" in data:
                calibration_size = tuple(
                    int(v) for v in data["image_size"]
                )

                if calibration_size != self.image_size:
                    raise ValueError(
                        "Resolusi kalibrasi {} tidak sesuai "
                        "dengan konfigurasi {}.".format(
                            calibration_size,
                            self.image_size
                        )
                    )

        if self.Q.shape != (4, 4):
            raise ValueError("Matriks Q harus berukuran 4x4.")

        if not np.all(np.isfinite(self.Q)):
            raise ValueError("Matriks Q mengandung nilai tidak valid.")

        if abs(self.Q[3, 2]) < 1e-12:
            raise ValueError("Parameter Q[3,2] tidak valid.")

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

    def _depth_to_disparity(self, depth):
        """
        Menghitung disparity berdasarkan matriks Q.

        Rumus:
            Z = Q[2,3] / (Q[3,2] * d + Q[3,3])
        """

        denominator = (
            self.Q[3, 2]
        )

        return (
            self.Q[2, 3] / depth - self.Q[3, 3]
        ) / denominator

    def _configure_disparity_range(self):
        """
        Menghitung rentang disparity untuk target 30-100 cm.
        """

        d_near = self._depth_to_disparity(
            self.min_depth_m
        )

        d_far = self._depth_to_disparity(
            self.max_depth_m
        )

        if not np.isfinite(d_near) or not np.isfinite(d_far):
            raise ValueError("Rentang disparity tidak valid.")

        if d_near <= 0 or d_far <= 0:
            raise ValueError(
                "Disparity target tidak positif. "
                "Periksa orientasi kamera dan kalibrasi stereo."
            )

        # Margin untuk toleransi pencarian disparity.
        margin = 8

        minimum = int(
            np.floor(min(d_near, d_far))
        ) - margin

        maximum = int(
            np.ceil(max(d_near, d_far))
        ) + margin

        if minimum < 0:
            raise ValueError(
                "Minimum disparity negatif."
            )

        required_range = maximum - minimum

        if self.requested_num_disparities is None:
            self.min_disparity = minimum

            self.num_disparities = int(
                np.ceil(required_range / 16.0) * 16
            )
        else:
            self.min_disparity = minimum
            self.num_disparities = self.requested_num_disparities

            if (
                self.min_disparity + self.num_disparities
                <= maximum
            ):
                raise ValueError(
                    "num_disparities yang diberikan terlalu kecil "
                    "untuk mencakup target 30-100 cm."
                )

        if (
            self.min_disparity + self.num_disparities
            >= IMAGE_WIDTH
        ):
            raise ValueError(
                "Rentang disparity terlalu besar untuk resolusi gambar."
            )

        self.expected_near_disparity = float(d_near)
        self.expected_far_disparity = float(d_far)

        print("\nStereo disparity configuration:")
        print("Minimum disparity:", self.min_disparity)
        print("Number of disparities:", self.num_disparities)
        print(
            "Expected disparity at {:.0f} cm: {:.2f} px".format(
                self.min_depth_m * 100, d_near
            )
        )
        print(
            "Expected disparity at {:.0f} cm: {:.2f} px".format(
                self.max_depth_m * 100, d_far
            )
        )

    def _create_matcher(self):
        """Membuat StereoSGBM matcher."""

        window_size = self.block_size

        self.matcher = cv2.StereoSGBM_create(
            minDisparity=self.min_disparity,
            numDisparities=self.num_disparities,
            blockSize=window_size,
            P1=8 * window_size ** 2,
            P2=32 * window_size ** 2,
<<<<<<< HEAD
            mode=getattr(cv2, "STEREO_SGBM_MODE_SGBM_3WAY", 0),
            **SGBM_OPTIONS
=======
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=100,
            speckleRange=2,
            mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
>>>>>>> 9aac6e86406ee2a1a018f7882543505295cbd100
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

        if self.gpu_maps is not None:
            try:
                output = []
                source = cv2.cuda_GpuMat()
                for image, index in ((left_image, 0), (right_image, 2)):
                    source.upload(image)
                    mapped = cv2.cuda.remap(source, self.gpu_maps[index],
                                            self.gpu_maps[index+1], cv2.INTER_LINEAR)
                    output.append(mapped.download())
                return tuple(output)
            except (AttributeError, TypeError, cv2.error) as error:
                print("[CUDA] remap gagal; kembali ke CPU:", error)
                self.gpu_maps = None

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
        Menghitung disparity dan depth.

        Return:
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
        return self.compute_rectified(left_rectified, right_rectified)

    def measure_color_pair(self, left, right, box, color):
        xyz, reason = self._measure_silhouette(left, right, box, color)
        if xyz is not None or reason == "pasangan warna ambigu":
            return xyz, reason

        # Siluet bisa terpotong atau berbeda antar kamera. Coba disparity
        # SGBM asli, tetapi hitung hanya piksel target yang didukung kedua mata.
        result = self.compute_rectified(left, right)
        x, y, w, h = box
        valid = result["valid_mask"][y:y+h, x:x+w]
        rows, cols = np.nonzero(valid)
        if rows.size:
            disparity = result["disparity"][y+rows, x+cols]
            right_x = x + cols - np.rint(disparity).astype(np.int32)
            inside = (right_x >= 0) & (right_x < right.shape[1])
            rows, cols, right_x = rows[inside], cols[inside], right_x[inside]
            valid[:] = False
            if rows.size:
                # cvtColor menerima gambar N x 1 x 3.
                def same_color(pixels):
                    hsv = cv2.cvtColor(pixels[:, None, :], cv2.COLOR_BGR2HSV)
                    mask = np.zeros(hsv.shape[:2], np.uint8)
                    for low, high in HSV_RANGES[color]:
                        mask |= cv2.inRange(hsv, low, high)
                    return mask[:, 0] != 0

                valid[rows, cols] = (same_color(left[y+rows, x+cols]) &
                                     same_color(right[y+rows, right_x]))
        xyz = self.estimate_region(result, box)
        count = np.count_nonzero(valid)
        if xyz is not None:
            disparity_values = result["disparity"][y:y+h, x:x+w][valid]
            return xyz, "SGBM {:.1f}px {}/{}px".format(
                np.median(disparity_values), count, valid.size)
        return None, "{}; SGBM {}/{}px".format(reason, count, valid.size)

    def _measure_silhouette(self, left, right, box, color):
        """Ukur disparity siluet objek polos pada pasangan yang sudah rectified."""
        x, y, w, h = box
        # Padding membedakan tepi objek dari tepi ROI yang memotong objek.
        pad = max(16, int(0.2 * max(w, h)))
        top = max(0, y - pad)
        bottom = min(left.shape[0], y + h + pad)

        def components(frame, start, end):
            patch = frame[top:bottom, start:end]
            found = []
            for item in self.color_detector.detect(patch):
                if item["color"] != color:
                    continue
                bx, by, bw, bh = item["bbox"]
                if bx == 0 or by == 0 or bx+bw == patch.shape[1] or by+bh == patch.shape[0]:
                    continue
                contour = item["contour"]
                moments = cv2.moments(contour)
                cx = start + moments["m10"] / moments["m00"]
                cy = top + moments["m01"] / moments["m00"]
                found.append((bx+start, by+top, bw, bh, cx, cy, contour))
            return found

        left_items = components(left, max(0, x-pad), min(left.shape[1], x+w+pad))
        selected = []
        for item in left_items:
            bx, by, bw, bh = item[:4]
            overlap_w = max(0, min(x+w, bx+bw) - max(x, bx))
            overlap_h = max(0, min(y+h, by+bh) - max(y, by))
            overlap = overlap_w * overlap_h
            if overlap >= 0.65 * (w*h + bw*bh - overlap):
                selected.append(item)
        if len(selected) != 1:
            return None, "siluet kiri tidak utuh"
        x, y, w, h, cx, cy, contour = selected[0]
        start = max(0, x - self.min_disparity - self.num_disparities - pad)
        end = min(right.shape[1], x+w - self.min_disparity + pad)
        if end <= start:
            return None, "di luar area stereo"
        matches = []
        for bx, by, bw, bh, rx, ry, other in components(right, start, end):
            disparity = cx - rx
            if not self.expected_far_disparity <= disparity <= self.expected_near_disparity:
                continue
            if abs(cy-ry) > min(10, max(4, 0.08*h)) or abs(h-bh) > max(5, 0.15*h):
                continue
            # Tepi kiri, pusat massa dan tepi kanan harus mendukung disparity serupa.
            edges = (x-bx, disparity, x+w-bx-bw)
            if np.ptp(edges) > max(4, 0.08*w):
                continue
            if cv2.matchShapes(contour, other, getattr(cv2, "CONTOURS_MATCH_I1", 1), 0) > 0.15:
                continue
            matches.append(disparity)
        if len(matches) != 1:
            return None, "pasangan warna ambigu" if matches else "tidak ada pasangan stereo valid"
        return (self.triangulator.reproject_point(cx, cy, matches[0]),
                "siluet {:.1f}px".format(matches[0]))

    def compute_rectified(self, left_rectified, right_rectified):
        """Kedua gambar berasal dari satu pemanggilan rectify()."""

        left_gray = cv2.cvtColor(
            left_rectified,
            cv2.COLOR_BGR2GRAY
        )

        right_gray = cv2.cvtColor(
            right_rectified,
            cv2.COLOR_BGR2GRAY
        )

        # OpenCV menghasilkan fixed-point disparity x16.
        disparity = self.matcher.compute(
            left_gray,
            right_gray
        ).astype(np.float32) / 16.0

        # Validasi rentang disparity.
        valid_disparity = (
            np.isfinite(disparity) &
            (disparity >= self.min_disparity) &
            (
                disparity <
                self.min_disparity + self.num_disparities
            )
        )

        # Reprojection disparity menjadi koordinat 3D.
        points_3d = cv2.reprojectImageTo3D(
            disparity,
            self.Q
        )

        depth_map = points_3d[:, :, 2].copy()

        valid_depth = (
            valid_disparity &
            np.isfinite(depth_map) &
            (depth_map >= self.min_depth_m) &
            (depth_map <= self.max_depth_m)
        )

        # Pastikan seluruh koordinat XYZ valid.
        valid_points = np.all(
            np.isfinite(points_3d),
            axis=2
        )

        valid_mask = valid_depth & valid_points

        depth_map[~valid_mask] = np.nan

        return {
            "left_rectified": left_rectified,
            "right_rectified": right_rectified,
            "disparity": disparity,
            "depth_map": depth_map,
            "points_3d": points_3d,
            "valid_mask": valid_mask
        }

    def estimate_region(
        self,
        result,
        bbox,
        min_valid_pixels=20,
        min_valid_ratio=0.15
    ):
        """
        Menghitung median XYZ pada bounding box objek.

        bbox = (x, y, width, height)

        Koordinat harus berasal dari citra rectified.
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

        total_pixels = roi_valid.size
        valid_count = int(np.count_nonzero(roi_valid))

        if valid_count < min_valid_pixels:
            return None

        if valid_count / float(total_pixels) < min_valid_ratio:
            return None

        roi_points = points_3d[y1:y2, x1:x2]
        valid_points = roi_points[roi_valid]

        valid_points = valid_points[
            np.all(np.isfinite(valid_points), axis=1)
        ]

        if len(valid_points) < min_valid_pixels:
            return None

        # Penyaringan outlier berdasarkan kedalaman median.
        median_z = np.median(valid_points[:, 2])

        deviations = np.abs(
            valid_points[:, 2] - median_z
        )

        mad = np.median(deviations)

        threshold = max(
            0.03,
            3.0 * 1.4826 * mad
        )

        filtered_points = valid_points[
            deviations <= threshold
        ]

        if len(filtered_points) < min_valid_pixels:
            return None

        median_xyz = np.median(
            filtered_points,
            axis=0
        )

        return {
            "X": float(median_xyz[0]),
            "Y": float(median_xyz[1]),
            "Z": float(median_xyz[2]),
            "valid_pixels": int(len(filtered_points)),
            "valid_ratio": float(
                len(filtered_points) / float(total_pixels)
            )
        }

    @staticmethod
    def create_disparity_visualization(disparity):
        """Membuat disparity map berwarna."""

        valid = (
            np.isfinite(disparity) &
            (disparity > 0)
        )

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

        minimum = float(np.percentile(values, 5))
        maximum = float(np.percentile(values, 95))

        if maximum <= minimum:
            visualization[valid] = 255
        else:
            normalized = (
                (disparity[valid] - minimum) /
                (maximum - minimum) * 255.0
            )

            visualization[valid] = np.clip(
                normalized,
                0,
                255
            ).astype(np.uint8)

        return cv2.applyColorMap(
            visualization,
            cv2.COLORMAP_JET
        )
