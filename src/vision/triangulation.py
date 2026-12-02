
"""
Triangulation untuk stereo vision.
Mengubah koordinat piksel dan disparity menjadi koordinat 3D.
"""

import numpy as np

from src.config import CALIBRATION_FILE


class Triangulator:
    def __init__(self, q_matrix=None):
        """
        q_matrix: matriks reprojection Q dari stereo calibration.
        Jika tidak diberikan, Q dibaca dari file NPZ.
        """
        if q_matrix is None:
            self.Q = self._load_q_matrix()
        else:
            self.Q = np.asarray(q_matrix, dtype=np.float64)

        if self.Q.shape != (4, 4):
            raise ValueError("Matriks Q harus berukuran 4x4.")

        if not np.all(np.isfinite(self.Q)):
            raise ValueError("Matriks Q mengandung nilai tidak valid.")

    @staticmethod
    def _load_q_matrix():
        """Memuat matriks Q dari file kalibrasi."""
        if not CALIBRATION_FILE.exists():
            raise FileNotFoundError(
                "File kalibrasi tidak ditemukan: {}".format(
                    CALIBRATION_FILE
                )
            )

        with np.load(str(CALIBRATION_FILE), allow_pickle=False) as data:
            if "Q" not in data:
                raise KeyError("Matriks Q tidak ditemukan dalam NPZ.")

            return data["Q"].astype(np.float64)

    def reproject_point(self, x, y, disparity):
        """
        Menghitung koordinat 3D dari satu titik.

        x, y       : koordinat piksel pada citra rectified kiri.
        disparity : selisih posisi piksel kiri dan kanan (piksel).

        Return:
            Dictionary berisi X, Y, Z dalam meter.
        """
        values = np.asarray([x, y, disparity], dtype=np.float64)

        if not np.all(np.isfinite(values)):
            raise ValueError("Input koordinat harus berupa angka valid.")

        if disparity <= 0:
            raise ValueError("Disparity harus lebih besar dari nol.")

        # Vektor homogen [x, y, disparity, 1].
        point = np.array(
            [x, y, disparity, 1.0],
            dtype=np.float64
        )

        # Reprojection menggunakan matriks Q.
        result = np.dot(self.Q, point)

        w = result[3]

        if not np.isfinite(w) or abs(w) < 1e-12:
            raise ValueError("Koordinat 3D tidak dapat dihitung.")

        xyz = result[:3] / w

        if not np.all(np.isfinite(xyz)):
            raise ValueError("Hasil koordinat 3D tidak valid.")

        return {
            "X": float(xyz[0]),
            "Y": float(xyz[1]),
            "Z": float(xyz[2])
        }
