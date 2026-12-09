"""Pelacakan patch lokal dengan referensi ORB tetap (koordinat rectified)."""
import cv2
import numpy as np

from src import config
from src.vision.detect_color import ColorDetector


def coverage(points, reference_area):
    hull = cv2.convexHull(np.asarray(points, dtype=np.float32))
    return cv2.contourArea(hull) / reference_area


class ObjectTracker:
    def __init__(self):
        self.orb = cv2.ORB_create(nfeatures=config.ORB_FEATURES, edgeThreshold=12)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
        self.detector = ColorDetector()
        self.generation = 0
        self.reset()

    def reset(self):
        self.generation += 1
        self.state = "IDLE"
        self.box = self.descriptors = self.points = None
        self.color = None
        self.message = "Klik objek bertekstur atau warna merah/hijau/biru"

    def select_object(self, frame, x, y, bgr=None):
        self.reset()
        height, width = frame.shape[:2]
        if not (0 <= x < width and 0 <= y < height):
            return False
        radius = config.SELECTION_SIZE // 2
        x1, y1 = max(0, x - radius), max(0, y - radius)
        patch = frame[y1:y + radius, x1:x + radius]
        h, w = patch.shape[:2]
        keys, descriptors = self.orb.detectAndCompute(patch, None)
        points = np.float32([k.pt for k in keys])
        if len(keys) < config.MIN_MATCHES or coverage(points, w*h) < 0.08:
            if bgr is not None:
                for item in self.detector.detect(bgr):
                    if (item["mask"][y, x] and
                            cv2.pointPolygonTest(item["contour"], (x, y), False) >= 0):
                        self.color = item["color"]
                        self.box = item["bbox"]
                        self.state, self.message = "LOCKED", ""
                        return True
            self.message = "Klik bagian merah/hijau/biru yang jelas atau area bertekstur"
            return False
        self.points, self.descriptors = points, descriptors
        self.corners = np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]])
        self.reference_area = w * h
        self.box = (x1, y1, w, h)
        self.state, self.message = "LOCKED", ""
        return True

    def update(self, frame, bgr=None):
        if self.box is None:
            return None
        if self.color and self.state == "LOST":
            return None
        candidate = self._match_color(bgr) if self.color else self._match(frame)
        if candidate is None:
            if self.state == "LOCKED":
                self.generation += 1  # Batalkan hasil depth yang masih diproses.
            self.state = "LOST"
            self.message = "Menunggu referensi yang sama di area terakhir"
            if self.color:
                self.message = "Warna hilang atau ambigu; klik ulang"
            return None
        self.box = candidate
        self.state, self.message = "LOCKED", ""
        return candidate

    def _match_color(self, frame):
        if frame is None:
            return None
        x, y, w, h = self.box
        margin = config.SEARCH_MARGIN
        x1, y1 = max(0, x-margin), max(0, y-margin)
        patch = frame[y1:y+h+margin, x1:x+w+margin]
        candidates = []
        for item in self.detector.detect(patch):
            if item["color"] != self.color:
                continue
            bx, by, bw, bh = item["bbox"]
            bx, by = bx+x1, by+y1
            overlap_w = max(0, min(x+w, bx+bw) - max(x, bx))
            overlap_h = max(0, min(y+h, by+bh) - max(y, by))
            if (0.65*w <= bw <= 1.5*w and 0.65*h <= bh <= 1.5*h
                    and overlap_w * overlap_h >= 0.3*w*h):
                candidates.append((bx, by, bw, bh))
        return candidates[0] if len(candidates) == 1 else None

    def _match(self, frame):
        x, y, w, h = self.box
        margin = config.SEARCH_MARGIN
        x1, y1 = max(0, x-margin), max(0, y-margin)
        patch = frame[y1:y+h+margin, x1:x+w+margin]
        keys, descriptors = self.orb.detectAndCompute(patch, None)
        if descriptors is None or len(keys) < config.MIN_MATCHES:
            return None
        pairs = self.matcher.knnMatch(self.descriptors, descriptors, k=2)
        # Satu keypoint frame tidak boleh memberi beberapa suara RANSAC.
        matches = {}
        for pair in pairs:
            if len(pair) == 2:
                a, b = pair
                if a.distance < config.MATCH_RATIO * b.distance:
                    previous = matches.get(a.trainIdx)
                    if previous is None or a.distance < previous.distance:
                        matches[a.trainIdx] = a
        if len(matches) < config.MIN_MATCHES:
            return None
        source = np.float32([self.points[m.queryIdx] for m in matches.values()])
        dest = np.float32([keys[m.trainIdx].pt for m in matches.values()])
        transform, mask = cv2.findHomography(source, dest, cv2.RANSAC, 3.0)
        if transform is None or mask is None:
            return None
        inliers = mask.ravel().astype(bool)
        if inliers.sum() < config.MIN_MATCHES or inliers.mean() < 0.60:
            return None
        if coverage(source[inliers], self.reference_area) < 0.08:
            return None
        quad = cv2.perspectiveTransform(self.corners[None], transform)[0]
        if not np.isfinite(quad).all() or not cv2.isContourConvex(quad):
            return None
        if (quad < 0).any() or (quad >= patch.shape[1::-1]).any():
            return None
        area = cv2.contourArea(quad, oriented=True)
        if not 0.4 * self.reference_area < area < 2.5 * self.reference_area:
            return None
        bx, by, bw, bh = cv2.boundingRect(quad)
        if area < 0.55 * bw * bh or not (0.65*w < bw < 1.55*w and 0.65*h < bh < 1.55*h):
            return None
        return x1 + bx, y1 + by, bw, bh
