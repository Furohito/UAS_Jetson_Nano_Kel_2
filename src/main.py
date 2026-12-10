"""Tampilan stereo interaktif. Jalankan dari root dengan python3 -m src.main."""
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from src import config
from src.communication.firmata_controller import FirmataController
from src.experiment.recording import TerminalRecorder, make_snapshot
from src.vision.detect_color import ColorDetector
from src.vision.measure_depth import StereoDepthEstimator
from src.vision.object_tracker import ObjectTracker


WINDOW = "UAS AI for Robotics"


class TargetSmoother:
    """Filter posisi ringan; reset ketika target hilang atau berganti."""
    def __init__(self, alpha):
        if not 0 < alpha <= 1:
            raise ValueError("Alpha harus di antara 0 dan 1.")
        self.alpha = alpha
        self.position = None

    def reset(self):
        self.position = None

    def update(self, centroid):
        if self.position is None:
            self.position = tuple(float(v) for v in centroid)
        else:
            self.position = tuple(old + self.alpha * (new - old)
                                  for old, new in zip(self.position, centroid))
        return self.position


def update_actuator(arduino, target, width, height, smoother):
    """Servo mengikuti target 2D; stereo tetap dipakai untuk pengukuran."""
    if target is None:
        smoother.reset()
        arduino.update(None)
    else:
        arduino.update_2d(smoother.update(target["centroid"]), width, height)


def save_test_snapshot(recorder, target, color, xyz, age, arduino, detail):
    """Simpan hanya saat target warna terdeteksi; depth boleh tidak valid."""
    if target is None:
        recorder.status = "Belum tersimpan: target warna tidak terdeteksi"
        return False
    snapshot = make_snapshot(target, color, xyz, age, arduino, detail)
    return recorder.save_snapshot(snapshot)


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
        scale = config.TRACKING_SCALE
        if not 0 < scale <= 1:
            raise ValueError("TRACKING_SCALE harus di antara 0 dan 1.")
        self.tracking_detector = ColorDetector(min_area=config.MIN_CONTOUR_AREA * scale * scale)
        self.gray = None
        self.color = "-"
        self.size = None
        self.save_requested = False

    def save_button_rect(self):
        width, height = self.size
        return (max(0, width - 170), max(0, height - 45), width - 8, height - 8)

    def mouse(self, event, x, y, flags, param):
        if event == cv2.EVENT_RBUTTONDOWN:
            self.tracker.reset()
            self.color = "-"
        if event != cv2.EVENT_LBUTTONDOWN or self.gray is None:
            return
        x1, y1, x2, y2 = self.save_button_rect()
        if x1 <= x <= x2 and y1 <= y <= y2:
            self.save_requested = True
            return
        w, h = self.size
        if 0 <= x < w and 0 <= y < h:
            x = x * self.gray.shape[1] // w
            y = y * self.gray.shape[0] // h
            self.color = "-"
            if self.tracker.select_object(self.gray, x, y, self.left):
                if self.tracker.color:
                    self.color = self.tracker.color
                    return
                bx, by, bw, bh = self.tracker.box
                colors = self.detector.detect(self.left[by:by+bh, bx:bx+bw])
                self.color = max(colors, key=lambda c: c["area"])["color"] if colors else "-"

    def selected_target(self, frame):
        """Jangan memilih warna atau target sebelum pengguna melakukan klik."""
        if self.tracker.state == "IDLE" or self.color not in config.HSV_RANGES:
            return None
        height, width = frame.shape[:2]
        scale = config.TRACKING_SCALE
        small = (cv2.resize(frame, (max(1, int(width * scale)),
                                    max(1, int(height * scale))),
                            interpolation=cv2.INTER_AREA) if scale < 1 else frame)
        matches = [d for d in self.tracking_detector.detect(small, color=self.color)
                   if d["color"] == self.color]
        if not matches:
            return None
        target = max(matches, key=lambda d: d["area"]).copy()
        sx, sy = width / float(small.shape[1]), height / float(small.shape[0])
        x, y, w, h = target["bbox"]
        x1, y1 = int(round(x * sx)), int(round(y * sy))
        x2, y2 = min(width, int(round((x + w) * sx))), min(height, int(round((y + h) * sy)))
        target["bbox"] = (x1, y1, x2 - x1, y2 - y1)
        cx, cy = target["centroid"]
        target["centroid"] = (min(width - 1, int(round(cx * sx))),
                              min(height - 1, int(round(cy * sy))))
        target["area"] *= sx * sy
        return target

    def update_tracking(self, gray, left):
        """Gunakan satu deteksi warna per frame untuk tracker dan aktuator."""
        tracker = self.tracker
        if tracker.state != "IDLE" and self.color in config.HSV_RANGES:
            target = self.selected_target(left)
            if target is None:
                if tracker.state == "LOCKED":
                    tracker.generation += 1
                tracker.state = "LOST"
                tracker.message = "Target warna tidak terlihat"
                return None, None
            tracker.box = target["bbox"]
            tracker.state, tracker.message = "LOCKED", ""
            return tracker.box, target
        return tracker.update(gray, left), None

    def show(self, left, gray, box, distance, coordinates, rates, diagnostics, target=None,
             actuator_status="Servo nonaktif", recording_status=""):
        self.left, self.gray = left, gray
        width = config.DISPLAY_WIDTH_PER_CAMERA
        self.size = (width, width * left.shape[0] // left.shape[1])
        panel = cv2.resize(left, self.size, interpolation=cv2.INTER_AREA)
        if target is not None:
            tx, ty, tw, th = target["bbox"]
            cx, cy = target["centroid"]
            sx, sy = width / left.shape[1], self.size[1] / left.shape[0]
            cv2.rectangle(panel, (int(tx*sx), int(ty*sy)),
                          (int((tx+tw)*sx), int((ty+th)*sy)), (0, 255, 255), 2)
            cv2.circle(panel, (int(cx*sx), int(cy*sy)), 5, (0, 255, 255), -1)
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
                     self.tracker.state, self.color),
                 "DISTANCE: " + distance, diagnostics, rates, actuator_status,
                 "S / SIMPAN CSV: simpan | R: reset | Q: keluar",
                 "CSV: " + recording_status]
        for i, text in enumerate(lines):
            pos = (8, 20 + 21*i)
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
            cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        x1, y1, x2, y2 = self.save_button_rect()
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (40, 140, 40), -1)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (255, 255, 255), 1)
        cv2.putText(canvas, "SIMPAN CSV", (x1 + 12, y2 - 11),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.imshow(WINDOW, canvas)


def run(camera, estimator, worker, arduino=None):
    view = StereoView()
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW, view.mouse)
    future = None
    sample = None
    recorder = TerminalRecorder(config.PROJECT_ROOT / "output" / "hasil_pengujian.csv")
    print("[CSV] Lokasi hasil: {}".format(recorder.path), flush=True)
    smoother = TargetSmoother(config.TARGET_SMOOTHING_ALPHA)
    previous_target = None
    previous_selection = view.tracker.generation
    target_generation = 0
    next_depth = 0
    counts = dict.fromkeys(("cam", "track", "depth", "display", "loop"), 0)
    rates = "FPS: measuring..."
    start = time.monotonic()
    perf_start = start
    perf_counts = 0
    perf = dict.fromkeys(("camera", "rectify", "right", "detect", "display"), 0.0)
    while True:
        perf_frame = time.monotonic()
        frames = camera.read()
        stamp = time.monotonic()
        perf["camera"] += stamp - perf_frame
        counts["cam"] += 1
        left = estimator.rectify_left(frames[0])
        gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
        perf_track = time.monotonic()
        perf["rectify"] += perf_track - stamp
        tracker = view.tracker
        if tracker.state != "IDLE":
            counts["track"] += 1
        box, target = view.update_tracking(gray, left)
        perf["detect"] += time.monotonic() - perf_track
        identity = (target["color"], target["centroid"]) if target else None
        if (tracker.generation != previous_selection or
                (identity is None) != (previous_target is None) or
                (identity is not None and previous_target is not None and
                 (identity[0] != previous_target[0] or
                  ((identity[1][0]-previous_target[1][0])**2 +
                   (identity[1][1]-previous_target[1][1])**2)**0.5 >
                  config.TARGET_MAX_DISPLACEMENT_PX))):
            target_generation += 1
            sample = None
            smoother.reset()
        previous_selection = tracker.generation
        previous_target = identity
        if future is not None and future.done():
            try:
                result = future.result()
                if measured_generation == target_generation:
                    sample = (measured_target, measured_at, result)
            except Exception as exc:
                print("[DEPTH] Pengukuran gagal:", exc)
                sample = None
            counts["depth"] += 1
            future = None
        if target and future is None and stamp >= next_depth:
            measured_target = (target["color"], target["centroid"])
            measured_at = stamp
            measured_generation = target_generation
            # Ambil kanan dari pasangan yang sama; jangan campur frame lain.
            right_start = time.monotonic()
            right = estimator.rectify_right(frames[1])
            perf["right"] += time.monotonic() - right_start
            future = worker.submit(measure, estimator, left, right,
                                   target["bbox"], target["color"])
            next_depth = stamp + config.DEPTH_INTERVAL_S
        distance = "N/A (menunggu depth)" if target else "N/A (target belum terdeteksi)"
        coordinates = "XYZ: N/A"
        diagnostics = "XYZ: N/A | DEPTH: N/A"
        valid_xyz = None
        valid_age = None
        if target and sample and sample[0][0] == target["color"]:
            age = time.monotonic() - sample[1]
            xyz, quality = sample[2]
            old_x, old_y = sample[0][1]
            x, y = target["centroid"]
            displacement = ((x-old_x)**2 + (y-old_y)**2)**0.5
            if age > config.DEPTH_MAX_AGE_S:
                distance = "N/A (hasil stereo terlambat: {:.1f} s)".format(age)
            elif displacement > config.TARGET_MAX_DISPLACEMENT_PX:
                distance = "N/A (target bergerak)"
            elif (xyz is None or
                  not all(np.isfinite(xyz.get(k, np.nan)) for k in ("X", "Y", "Z")) or
                  not config.MIN_DEPTH_M <= xyz["Z"] <= config.MAX_DEPTH_M):
                distance = "N/A"
                diagnostics = "DEPTH: " + quality
            else:
                valid_xyz, valid_age = xyz, age
                distance = "{:.1f} cm ({:.2f} s ago)".format(xyz["Z"] * 100, age)
                coordinates = "XYZ: {:.2f}, {:.2f}, {:.2f} m".format(
                    xyz["X"], xyz["Y"], xyz["Z"])
                diagnostics = "XYZ: {:.2f}, {:.2f}, {:.2f} m | {}".format(
                    xyz["X"], xyz["Y"], xyz["Z"], quality)
        if arduino is not None:
            update_actuator(arduino, target, left.shape[1], left.shape[0], smoother)
            actuator_status = "{} | PAN {:.1f} TILT {:.1f} | LASER {}".format(
                arduino.status, arduino.pan, arduino.tilt,
                "ON" if arduino.laser_on else "OFF")
        else:
            actuator_status = "Servo nonaktif | laser OFF"
        perf_display = time.monotonic()
        view.show(left, gray, box, distance, coordinates, rates, diagnostics, target,
                   actuator_status, recorder.status)
        key = cv2.waitKey(1) & 0xff
        perf["display"] += time.monotonic() - perf_display
        perf_counts += 1
        if key in (ord("q"), ord("Q")):
            break
        if view.save_requested or key in (ord("s"), ord("S")):
            view.save_requested = False
            save_test_snapshot(recorder, target, view.color, valid_xyz, valid_age,
                               arduino, "{} | {}".format(distance, diagnostics))
        if key in (ord("r"), ord("R")):
            tracker.reset()
            view.color = "-"
        counts["display"] += 1
        counts["loop"] += 1
        now = time.monotonic()
        if now - perf_start >= config.PERF_LOG_INTERVAL_S and perf_counts:
            print("[PERF] mean ms/frame " + " ".join(
                "{}={:.1f}".format(k, 1000 * perf[k] / perf_counts)
                for k in ("camera", "rectify", "right", "detect", "display")), flush=True)
            perf = dict.fromkeys(perf, 0.0)
            perf_counts = 0
            perf_start = now
        if now - start >= config.FPS_INTERVAL_S:
            rates = "FPS " + "  ".join("{}:{:.1f}".format(k, counts[k] / (now-start))
                                       for k in ("cam", "track", "depth", "display", "loop"))
            counts = dict.fromkeys(counts, 0)
            start = now


def main():
    from src.vision.stereo_camera import StereoCamera

    estimator = StereoDepthEstimator()
    estimator.enable_cuda_rectification()
    try:
        with StereoCamera() as camera, ThreadPoolExecutor(max_workers=1) as worker:
            if config.ENABLE_SERVO or config.ENABLE_LASER:
                with FirmataController() as arduino:
                    run(camera, estimator, worker, arduino)
            else:
                run(camera, estimator, worker)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
