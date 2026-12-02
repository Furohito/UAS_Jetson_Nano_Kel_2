
"""
Pengujian file stereo_calibration.npz.

Jalankan dari root proyek:
python -m unittest discover -s tests -p "test_*.py" -v
"""

import unittest
import numpy as np

from src.config import CALIBRATION_FILE


class TestCalibration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not CALIBRATION_FILE.is_file():
            raise FileNotFoundError(
                "File kalibrasi tidak ditemukan: {}".format(
                    CALIBRATION_FILE
                )
            )

        cls.data = np.load(
            str(CALIBRATION_FILE),
            allow_pickle=False
        )

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "data"):
            cls.data.close()

    def test_required_keys(self):
        """Memeriksa kelengkapan parameter kalibrasi."""

        required_keys = [
            "K1", "D1",
            "K2", "D2",
            "R", "T",
            "E", "F",
            "R1", "R2",
            "P1", "P2",
            "Q",
            "mapLx", "mapLy",
            "mapRx", "mapRy"
        ]

        missing_keys = [
            key for key in required_keys
            if key not in self.data.files
        ]

        self.assertEqual(
            missing_keys,
            [],
            "Parameter NPZ tidak lengkap: {}".format(missing_keys)
        )

    def test_camera_matrix_shape(self):
        """Memeriksa bentuk matriks kamera."""

        for key in ("K1", "K2", "R", "R1", "R2"):
            self.assertEqual(
                self.data[key].shape,
                (3, 3),
                "{} harus berukuran 3x3".format(key)
            )

    def test_projection_matrix_shape(self):
        """Memeriksa matriks proyeksi dan Q."""

        self.assertEqual(self.data["P1"].shape, (3, 4))
        self.assertEqual(self.data["P2"].shape, (3, 4))
        self.assertEqual(self.data["Q"].shape, (4, 4))

    def test_translation_and_baseline(self):
        """Memeriksa translasi dan baseline stereo."""

        translation = np.asarray(
            self.data["T"],
            dtype=np.float64
        )

        self.assertEqual(translation.size, 3)
        self.assertTrue(np.all(np.isfinite(translation)))

        baseline = float(np.linalg.norm(translation))

        self.assertGreater(baseline, 0.0)
        self.assertLess(
            baseline,
            1.0,
            "Baseline lebih dari 1 meter. Periksa satuan T."
        )

    def test_rectification_maps(self):
        """Memeriksa ukuran rectification maps."""

        map_keys = ["mapLx", "mapLy", "mapRx", "mapRy"]

        for key in map_keys:
            self.assertEqual(
                self.data[key].ndim,
                2,
                "{} harus berupa array 2D".format(key)
            )

        left_shape = self.data["mapLx"].shape
        right_shape = self.data["mapRx"].shape

        self.assertEqual(left_shape, self.data["mapLy"].shape)
        self.assertEqual(right_shape, self.data["mapRy"].shape)
        self.assertEqual(left_shape, right_shape)

    def test_calibration_values_are_finite(self):
        """Memastikan parameter numerik tidak mengandung NaN."""

        numeric_keys = [
            "K1", "D1",
            "K2", "D2",
            "R", "T",
            "Q", "P1", "P2"
        ]

        for key in numeric_keys:
            values = np.asarray(
                self.data[key],
                dtype=np.float64
            )

            self.assertTrue(
                np.all(np.isfinite(values)),
                "{} mengandung NaN atau infinity".format(key)
            )


if __name__ == "__main__":
    unittest.main()
