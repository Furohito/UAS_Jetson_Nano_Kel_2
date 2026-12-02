
import argparse
import json
import cv2
import numpy as np
import os
import csv
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def prepare_live_calibration():
    """Only publish the new calibration once the guided capture and checks pass."""
    root = Path("kalibrasi_live").resolve()
    root.mkdir(exist_ok=True)
    saved = root / "stereo_calibration.npz"
    if not saved.is_file():
        scripts = Path(__file__).resolve().parent
        session = Path(tempfile.mkdtemp(prefix="sesi_", dir=str(root)))
        print("Kalibrasi pertama: tahan papan diam, lalu SPACE pada setiap pose.", flush=True)
        subprocess.run([sys.executable, str(scripts / "capture_pairs.py"), "kalibrasi",
                        "--output", "pairs"], cwd=str(session), check=True)
        subprocess.run([sys.executable, str(scripts / "calibrate_stereo.py"), "pairs",
                        "--live"], cwd=str(session), check=True)
        os.replace(str(session / saved.name), str(saved))
    return str(saved)


def live_matcher(q, width):
    # At half resolution horizontal disparity is also halved.
    if q[3, 2] == 0 or not np.all(np.isfinite(q)):
        raise ValueError("Matriks Q kalibrasi tidak valid.")
    limits = [(q[2, 3] / z - q[3, 3]) / q[3, 2] / 2 for z in (0.25, 3.0)]
    minimum = int(np.floor(min(limits))) - 2
    span = int(np.ceil((max(limits) + 3 - minimum) / 16)) * 16
    if span >= width // 2 or max(abs(minimum), abs(minimum + span)) >= width // 2:
        raise ValueError("Rentang disparitas tidak mencakup pusat gambar. Periksa kalibrasi.")
    matcher = cv2.StereoSGBM_create(minDisparity=minimum, numDisparities=span,
                                    blockSize=5, P1=200, P2=800, uniquenessRatio=12,
                                    disp12MaxDiff=1, speckleWindowSize=50, speckleRange=2)
    return matcher, minimum


def center_distance(disparity, minimum, q):
    h, w = disparity.shape
    roi = disparity[h//2-8:h//2+8, w//2-8:w//2+8]
    good = roi > (minimum - 1) * 16
    denominator = q[3, 2] * (roi[good].astype(float) / 8) + q[3, 3]
    z = q[2, 3] / denominator[denominator != 0]
    z = z[np.isfinite(z) & (z >= 0.25) & (z <= 3)]
    if z.size < roi.size // 2:
        return None
    median = float(np.median(z))
    if np.percentile(z, 75) - np.percentile(z, 25) > 0.15 * median:
        return None
    return median


def run_live(path):
    from capture_pairs import Camera, FLIP_LEFT, FLIP_RIGHT
    with np.load(path) as cal:
        if tuple(cal["image_size"]) != (1280, 720):
            raise ValueError("Mode live memerlukan kalibrasi 1280 x 720.")
        if abs(cal["P2"][0, 3]) <= abs(cal["P2"][1, 3]):
            raise ValueError("Kalibrasi tidak menghasilkan stereo horizontal.")
        q = cal["Q"]
        matcher, minimum = live_matcher(q, 640)
        maps = [cv2.convertMaps(cal["map" + side + "x"][::2, ::2],
                                cal["map" + side + "y"][::2, ::2], cv2.CV_16SC2)
                for side in ("L", "R")]
    cameras = []
    last = [None, None]
    try:
        for sensor, flip in enumerate((FLIP_LEFT, FLIP_RIGHT)):
            cameras.append(Camera(sensor, flip))
        since = time.monotonic()
        while True:
            frames = [cam.read() for cam in cameras]
            if any(frame is old for frame, old in zip(frames, last)):
                if cv2.waitKey(5) & 0xff == ord("q"):
                    break
                if time.monotonic() - since > 3:
                    raise RuntimeError("Salah satu kamera berhenti mengirim gambar.")
                continue
            since = time.monotonic()
            last = frames
            left, right = [cv2.remap(im, mx, my, cv2.INTER_LINEAR)
                           for im, (mx, my) in zip(frames, maps)]
            disparity = matcher.compute(cv2.cvtColor(left, cv2.COLOR_BGR2GRAY),
                                        cv2.cvtColor(right, cv2.COLOR_BGR2GRAY))
            z = center_distance(disparity, minimum, q)
            cv2.rectangle(left, (312, 172), (327, 187), (0, 255, 255), 1)
            text = ("Z tengah: {:.1f} cm".format(z * 100) if z is not None
                    else "Belum valid: isi kotak dengan satu permukaan bertekstur")
            preview = np.hstack((right, left))
            cv2.putText(preview, text, (12, 32), cv2.FONT_HERSHEY_SIMPLEX,
                        0.72, (0, 255, 255), 2)
            cv2.imshow("Sensor 1 | Sensor 0 - S: catat jarak, Q: keluar", preview)
            key = cv2.waitKey(1) & 0xff
            if key == ord("q"):
                break
            if key == ord("s") and z is not None:
                with open("jarak_live.csv", "a", newline="") as log:
                    writer = csv.writer(log)
                    if log.tell() == 0:
                        writer.writerow(["waktu_lokal", "z_meter"])
                    writer.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), round(z, 4)])
                print("Tercatat: {:.1f} cm".format(z * 100), flush=True)
    finally:
        for cam in cameras:
            cam.close()
        cv2.destroyAllWindows()

# ============================================================
# CONFIGURATION
# ============================================================
CALIB_FILE = "stereo_calibration.npz"

LEFT_FILE = "pairs/left_01.png"
RIGHT_FILE = "pairs/right_01.png"
parser = argparse.ArgumentParser(description="Ukur jarak dari satu pasangan objek diam.")
parser.add_argument("folder", nargs="?", help="Folder sesi dari capture_pairs.py ukur")
parser.add_argument("--kalibrasi")
parser.add_argument("--live", action="store_true", help="Kalibrasi sekali lalu ukur langsung")
parser.add_argument("--hasil-json", help="Simpan angka pengukuran untuk tabel UAS")
args = parser.parse_args()
if args.live:
    if args.folder or args.hasil_json:
        parser.error("--live menggunakan kamera; folder dan --hasil-json untuk mode foto.")
    run_live(args.kalibrasi or prepare_live_calibration())
    sys.exit(0)
CALIB_FILE = args.kalibrasi or CALIB_FILE
if args.folder:
    LEFT_FILE = os.path.join(args.folder, "left_00.png")
    RIGHT_FILE = os.path.join(args.folder, "right_00.png")

OUTPUT_LEFT = "rectified_left.png"
OUTPUT_RIGHT = "rectified_right.png"
OUTPUT_DISP = "disparity.png"
OUTPUT_DEPTH = "depth_map.png"

# ============================================================
# LOAD CALIBRATION
# ============================================================
if not os.path.exists(CALIB_FILE):
    raise FileNotFoundError(CALIB_FILE)

C = np.load(CALIB_FILE)

required = [
    "image_size",
    "Q",
    "mapLx", "mapLy",
    "mapRx", "mapRy"
]

for key in required:
    if key not in C:
        raise RuntimeError(f"Calibration missing: {key}")

# ============================================================
# LOAD IMAGES
# ============================================================
left = cv2.imread(LEFT_FILE)
right = cv2.imread(RIGHT_FILE)

if left is None or right is None:
    raise RuntimeError("Gambar input tidak ditemukan.")

if left.shape != right.shape:
    raise RuntimeError("Ukuran gambar kiri dan kanan berbeda.")

h, w = left.shape[:2]
calib_size = tuple(C["image_size"])

if (w, h) != calib_size:
    raise RuntimeError(
        f"Resolusi input {(w, h)} berbeda dengan "
        f"kalibrasi {calib_size}. "
        "Capture dan calibration harus konsisten."
    )

if np.mean(left) < 1 or np.mean(right) < 1:
    raise RuntimeError("Input gambar kemungkinan hitam.")

# ============================================================
# RECTIFICATION
# ============================================================
l = cv2.remap(
    left,
    C["mapLx"],
    C["mapLy"],
    cv2.INTER_LINEAR,
    borderMode=cv2.BORDER_CONSTANT
)

r = cv2.remap(
    right,
    C["mapRx"],
    C["mapRy"],
    cv2.INTER_LINEAR,
    borderMode=cv2.BORDER_CONSTANT
)

if np.mean(l) < 1 or np.mean(r) < 1:
    raise RuntimeError(
        "Rectified image hitam. "
        "Periksa calibration map dan resolusi."
    )

cv2.imwrite(OUTPUT_LEFT, l)
cv2.imwrite(OUTPUT_RIGHT, r)

# ============================================================
# GRAYSCALE
# ============================================================
gl = cv2.cvtColor(l, cv2.COLOR_BGR2GRAY)
gr = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY)

# ============================================================
# STEREO SGBM
# ============================================================
block = 5

num_disp = 128
num_disp = (num_disp // 16) * 16

sgbm = cv2.StereoSGBM_create(
    minDisparity=0,
    numDisparities=num_disp,
    blockSize=block,
    P1=8 * block * block,
    P2=32 * block * block,
    disp12MaxDiff=1,
    uniquenessRatio=10,
    speckleWindowSize=100,
    speckleRange=2,
    mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
)

# ============================================================
# DISPARITY
# ============================================================
disp = sgbm.compute(gl, gr).astype(np.float32) / 16.0

valid_disp = np.isfinite(disp) & (disp > 0)

print("\nDisparity statistics:")
print("Min:", np.min(disp))
print("Max:", np.max(disp))
print("Valid pixels:", np.count_nonzero(valid_disp))
print(
    "Valid percentage:",
    np.count_nonzero(valid_disp) / disp.size * 100
)

# ============================================================
# DISPARITY VISUALIZATION
# ============================================================
show = np.zeros((h, w), dtype=np.uint8)

if np.count_nonzero(valid_disp) > 0:
    values = disp[valid_disp]

    dmin = np.percentile(values, 5)
    dmax = np.percentile(values, 95)

    if dmax > dmin:
        show[valid_disp] = np.clip(
            (disp[valid_disp] - dmin) /
            (dmax - dmin) * 255,
            0, 255
        ).astype(np.uint8)

color_disp = cv2.applyColorMap(
    show, cv2.COLORMAP_JET
)

color_disp[~valid_disp] = 0

cv2.imwrite(OUTPUT_DISP, color_disp)

# ============================================================
# DEPTH REPROJECTION
# ============================================================
xyz = cv2.reprojectImageTo3D(
    disp,
    C["Q"],
    handleMissingValues=True
)

z = xyz[:, :, 2]

valid_depth = (
    valid_disp &
    np.isfinite(z) &
    (z > 0) &
    (z < 10)
)

# ============================================================
# CENTER ROI
# ============================================================
roi_size = 30

cx = w // 2
cy = h // 2

roi_x1 = max(0, cx - roi_size // 2)
roi_x2 = min(w, cx + roi_size // 2)

roi_y1 = max(0, cy - roi_size // 2)
roi_y2 = min(h, cy + roi_size // 2)

roi_z = z[roi_y1:roi_y2, roi_x1:roi_x2]
roi_valid = valid_depth[
    roi_y1:roi_y2,
    roi_x1:roi_x2
]

depth_values = roi_z[roi_valid]
marked = l.copy()
cv2.rectangle(marked, (roi_x1, roi_y1), (roi_x2 - 1, roi_y2 - 1), (0, 255, 255), 1)
cv2.imwrite("target_roi.png", marked)

print("\nDepth estimation:")
print(f"Area ukur valid: {len(depth_values)}/{roi_valid.size} piksel (lihat target_roi.png)")

if len(depth_values) >= 20:
    depth_m = float(np.median(depth_values))

    print(f"Median depth: {depth_m:.3f} m")
    print(f"Valid ROI pixels: {len(depth_values)}")

else:
    depth_m = None

    print("No reliable center depth.")
    print(f"Valid ROI pixels: {len(depth_values)}")

# ============================================================
# DEPTH MAP VISUALIZATION
# ============================================================
depth_show = np.zeros((h, w), dtype=np.uint8)

depth_show[valid_depth] = np.clip(
    z[valid_depth] / 5.0 * 255,
    0, 255
).astype(np.uint8)

depth_color = cv2.applyColorMap(
    depth_show,
    cv2.COLORMAP_JET
)

depth_color[~valid_depth] = 0

cv2.imwrite(OUTPUT_DEPTH, depth_color)

# ============================================================
# REPORT
# ============================================================
print("\nOutput files:")
print(OUTPUT_LEFT)
print(OUTPUT_RIGHT)
print(OUTPUT_DISP)
print(OUTPUT_DEPTH)
if args.hasil_json:
    with open(args.hasil_json, "w") as result:
        json.dump({"jarak_m": depth_m, "piksel_valid": len(depth_values)}, result)
