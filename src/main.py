"""Tampilan stereo interaktif. Jalankan dari root dengan python3 -m src.main."""
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from src import config
from src.laser.servo_control import ServoController
from src.laser.servo_tracking import ServoTracker
from src.vision.detect_color import ColorDetector
from src.vision.measure_depth import StereoDepthEstimator
from src.vision.object_tracker import ObjectTracker


WINDOW = "UAS AI for Robotics"


def measure(estimator, left, right, box, color=None):
    # Simpan pasangan dan ROI dari frame yang sama di dalam pekerjaan ini.
    if color:
        return estimator.measure_color_pair(left, right, box, color)
    x, y, w, h = box
    center = (x + w//4, y + h//4, w//2, h//2)
    result = estimator.compute_rectified(left, right)
    xyz = estimator.estimate_region(result, center)
    roi = center
    rx, ry, rw, rh = roi
    valid = result["valid_mask"][ry:ry+rh, rx:rx+rw]
    count = np.count_nonzero(valid)
    if xyz is not None:
        disparity = result["disparity"][ry:ry+rh, rx:rx+rw][valid]
        return xyz, "SGBM {:.1f}px {}/{}px".format(np.median(disparity), count, valid.size)
    return None, "SGBM {}/{}px valid".format(count, valid.size)


class StereoView:
    def __init__(self):
        self.tracker = ObjectTracker()
        self.detector = ColorDetector()
        self.gray = None
        self.color = "-"
        self.size = None

    def mouse(self, event, x, y, flags, param):
        if event == cv2.EVENT_RBUTTONDOWN:
            self.tracker.reset()
        if event != cv2.EVENT_LBUTTONDOWN or self.gray is None:
            return
        w, h = self.size
        if 0 <= x < w and 0 <= y < h:
            x = x * self.gray.shape[1] // w
            y = y * self.gray.shape[0] // h
            if self.tracker.select_object(self.gray, x, y, self.left):
                if self.tracker.color:
                    self.color = self.tracker.color
                    return
                bx, by, bw, bh = self.tracker.box
                colors = self.detector.detect(self.left[by:by+bh, bx:bx+bw])
                self.color = max(colors, key=lambda c: c["area"])["color"] if colors else "-"

    def show(self, left, gray, box, distance, coordinates, rates, diagnostics):
        self.left, self.gray = left, gray
        width = config.DISPLAY_WIDTH_PER_CAMERA
        self.size = (width, width * left.shape[0] // left.shape[1])
        panel = cv2.resize(left, self.size, interpolation=cv2.INTER_AREA)
        if box is not None:
            x, y, w, h = box
            sx, sy = width / left.shape[1], self.size[1] / left.shape[0]
            cv2.rectangle(panel, (int(x*sx), int(y*sy)),
                          (int((x+w)*sx), int((y+h)*sy)), (0, 255, 0), 2)
            cv2.circle(panel, (int((x+w/2)*sx), int((y+h/2)*sy)), 3, (0, 255, 0), -1)
            labels = ["JARAK: " + distance, coordinates]
            label_y = int((y+h)*sy) + 18
            if label_y + 18 >= self.size[1] - 4:
                label_y = max(16, int(y*sy) - 24)
            for i, label in enumerate(labels):
                label_width = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0]
                label_x = max(2, min(int(x*sx), width - label_width - 3))
                pos = (label_x, label_y + 18*i)
                cv2.putText(panel, label, pos,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
                cv2.putText(panel, label, pos,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        canvas = panel
        method = "HSV COLOR" if self.tracker.color else "ORB FEATURE MATCHING"
        lines = ["CAM: L+R OK | METHOD: " + method,
                 "TRACKING: {} | COLOR (selection): {}".format(
                     self.tracker.state, self.color if box else "-"),
                 "DISTANCE: " + distance, diagnostics, rates, self.tracker.message]
        for i, text in enumerate(lines):
            pos = (8, 20 + 21*i)
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.imshow(WINDOW, canvas)


def run(camera, estimator, worker, servo_tracker=None):
    view = StereoView()
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW, view.mouse)
    future = None
    sample = None
    next_depth = 0
    counts = dict.fromkeys(("cam", "track", "depth", "display", "loop"), 0)
    rates = "FPS: measuring..."
    start = time.monotonic()
    while True:
        frames = camera.read()
        stamp = time.monotonic()
        counts["cam"] += 1
        left, right = estimator.rectify(*frames)
        gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
        tracker = view.tracker
        if tracker.state != "IDLE":
            counts["track"] += 1
        box = tracker.update(gray, left)
        if servo_tracker is not None:
            servo_tracker.update(
                box if tracker.state == "LOCKED" and view.color != "-" else None,
                left.shape[1], left.shape[0], stamp
            )
        if future is not None and future.done():
            sample = (generation, measured_at, future.result())
            counts["depth"] += 1
            future = None
        if box and future is None and stamp >= next_depth:
            generation, measured_at = tracker.generation, stamp
            future = worker.submit(measure, estimator, left, right, box, tracker.color)
            next_depth = stamp + config.DEPTH_INTERVAL_S
        distance = "N/A (menunggu depth)" if box else "N/A (target belum terkunci)"
        coordinates = "XYZ: N/A"
        diagnostics = "XYZ: N/A | DEPTH: N/A"
        if box and sample and sample[0] == tracker.generation:
            age = time.monotonic() - sample[1]
            xyz, quality = sample[2]
            if age > config.DEPTH_MAX_AGE_S:
                distance = "N/A (hasil stereo terlambat: {:.1f} s)".format(age)
            elif xyz is None:
                distance = "N/A"
                diagnostics = "DEPTH: " + quality
            else:
                distance = "{:.1f} cm ({:.2f} s ago)".format(xyz["Z"] * 100, age)
                coordinates = "XYZ: {:.2f}, {:.2f}, {:.2f} m".format(
                    xyz["X"], xyz["Y"], xyz["Z"])
                diagnostics = "XYZ: {:.2f}, {:.2f}, {:.2f} m | {}".format(
                    xyz["X"], xyz["Y"], xyz["Z"], quality)
        view.show(left, gray, box, distance, coordinates, rates, diagnostics)
        key = cv2.waitKey(1) & 0xff
        if key in (ord("q"), ord("Q")):
            break
        if key in (ord("r"), ord("R")):
            tracker.reset()
        counts["display"] += 1
        counts["loop"] += 1
        now = time.monotonic()
        if now - start >= config.FPS_INTERVAL_S:
            rates = "FPS " + "  ".join("{}:{:.1f}".format(k, counts[k] / (now-start))
                                       for k in ("cam", "track", "depth", "display", "loop"))
            counts = dict.fromkeys(counts, 0)
            start = now


def main():
    from src.vision.stereo_camera import StereoCamera

    if config.ENABLE_LASER:
        raise RuntimeError("Laser belum diintegrasikan dan harus tetap nonaktif.")
    estimator = StereoDepthEstimator()
    estimator.enable_cuda_rectification()
    try:
        with StereoCamera() as camera, ThreadPoolExecutor(max_workers=1) as worker:
            if config.ENABLE_SERVO:
                # 1.0–2.0 ms pada 45–135 derajat sesuai rumus 2.5 + angle/18.
                with ServoController(
                    pan_pin=config.SERVO_PAN_PIN, tilt_pin=config.SERVO_TILT_PIN,
                    min_angle=config.SERVO_MIN_ANGLE, max_angle=config.SERVO_MAX_ANGLE,
                    min_pulse_ms=0.5 + config.SERVO_MIN_ANGLE / 90.0,
                    max_pulse_ms=0.5 + config.SERVO_MAX_ANGLE / 90.0
                ) as servo:
                    run(camera, estimator, worker, ServoTracker(servo))
            else:
                run(camera, estimator, worker)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
