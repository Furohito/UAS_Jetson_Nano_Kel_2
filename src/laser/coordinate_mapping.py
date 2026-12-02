
"""
Coordinate Mapping untuk sistem pan-tilt SG90.

Input:
    X, Y, Z dalam koordinat kamera (meter).

Output:
    Sudut pan dan tilt dalam derajat.

Asumsi:
    - X positif: objek ke kanan.
    - Y positif: objek ke bawah.
    - Z positif: objek di depan kamera.
    - Posisi tengah servo: 90 derajat.
"""

import math


class CoordinateMapper:

    def __init__(
        self,
        pan_center=90.0,
        tilt_center=90.0,
        pan_min=10.0,
        pan_max=170.0,
        tilt_min=10.0,
        tilt_max=170.0,
        pan_direction=1.0,
        tilt_direction=1.0
    ):
        self.pan_center = float(pan_center)
        self.tilt_center = float(tilt_center)

        self.pan_min = float(pan_min)
        self.pan_max = float(pan_max)
        self.tilt_min = float(tilt_min)
        self.tilt_max = float(tilt_max)

        self.pan_direction = float(pan_direction)
        self.tilt_direction = float(tilt_direction)

        if not (self.pan_min < self.pan_max):
            raise ValueError("Batas pan tidak valid.")

        if not (self.tilt_min < self.tilt_max):
            raise ValueError("Batas tilt tidak valid.")

        if not (self.pan_min <= self.pan_center <= self.pan_max):
            raise ValueError("Pan center di luar batas servo.")

        if not (self.tilt_min <= self.tilt_center <= self.tilt_max):
            raise ValueError("Tilt center di luar batas servo.")

        if self.pan_direction not in (-1.0, 1.0):
            raise ValueError("pan_direction harus -1 atau 1.")

        if self.tilt_direction not in (-1.0, 1.0):
            raise ValueError("tilt_direction harus -1 atau 1.")

    @staticmethod
    def _validate_xyz(x, y, z):
        values = (x, y, z)

        for value in values:
            if not math.isfinite(float(value)):
                raise ValueError("Koordinat XYZ harus finite.")

        if z <= 0:
            raise ValueError("Target harus berada di depan kamera (Z > 0).")

    @staticmethod
    def _clamp(value, minimum, maximum):
        return max(minimum, min(value, maximum))

    def map_xyz(self, x, y, z):
        """
        Mengubah koordinat XYZ menjadi sudut servo.

        Return:
            {
                "pan": sudut pan,
                "tilt": sudut tilt,
                "pan_raw": sudut pan sebelum pembatasan,
                "tilt_raw": sudut tilt sebelum pembatasan
            }
        """

        self._validate_xyz(x, y, z)

        # Sudut arah horizontal.
        pan_angle = math.degrees(
            math.atan2(x, z)
        )

        # Sudut arah vertikal.
        horizontal_distance = math.sqrt(x * x + z * z)

        tilt_angle = math.degrees(
            math.atan2(-y, horizontal_distance)
        )

        # Konversi sudut relatif menjadi sudut servo.
        pan_raw = (
            self.pan_center +
            self.pan_direction * pan_angle
        )

        tilt_raw = (
            self.tilt_center +
            self.tilt_direction * tilt_angle
        )

        # Batasi sudut agar tidak melewati batas konfigurasi.
        pan_command = self._clamp(
            pan_raw,
            self.pan_min,
            self.pan_max
        )

        tilt_command = self._clamp(
            tilt_raw,
            self.tilt_min,
            self.tilt_max
        )

        return {
            "pan": float(pan_command),
            "tilt": float(tilt_command),
            "pan_raw": float(pan_raw),
            "tilt_raw": float(tilt_raw)
        }
