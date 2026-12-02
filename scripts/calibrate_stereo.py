
import argparse
import cv2
import numpy as np
import glob
import os

# ============================================================
# CONFIGURATION
# ============================================================
PATTERN = (7, 9)
SQUARE_SIZE = 0.020

parser = argparse.ArgumentParser(description="Kalibrasi dari satu folder pasangan gambar.")
parser.add_argument("folder", nargs="?", default="pairs")
parser.add_argument("--live", action="store_true", help="Periksa kualitas untuk pengukuran live 720p")
args = parser.parse_args()
PAIRS_DIR = args.folder
MIN_PAIRS = 12
OUTPUT_NPZ = "stereo_calibration.npz"

# ============================================================
# OBJECT POINTS
# ============================================================
objp = np.zeros(
    (PATTERN[0] * PATTERN[1], 3),
    np.float32
)

objp[:, :2] = np.mgrid[
    0:PATTERN[0], 0:PATTERN[1]
].T.reshape(-1, 2)

objp *= SQUARE_SIZE

objpts = []
ptsL = []
ptsR = []

image_size = None

criteria = (
    cv2.TERM_CRITERIA_EPS +
    cv2.TERM_CRITERIA_MAX_ITER,
    30,
    0.001
)

# ============================================================
# LOAD AND DETECT CHESSBOARD
# ============================================================
files = sorted(
    glob.glob(os.path.join(PAIRS_DIR, "left_*.png"))
)

print(f"Total left images: {len(files)}")

for lf in files:
    rf = os.path.join(PAIRS_DIR, os.path.basename(lf).replace("left_", "right_", 1))

    if not os.path.exists(rf):
        print(f"SKIP: pasangan tidak ditemukan {lf}")
        continue

    left = cv2.imread(lf, cv2.IMREAD_GRAYSCALE)
    right = cv2.imread(rf, cv2.IMREAD_GRAYSCALE)

    if left is None or right is None:
        print(f"SKIP: gagal membaca {lf}")
        continue

    if left.shape != right.shape:
        print(f"SKIP: resolusi kiri/kanan berbeda")
        continue

    size = (left.shape[1], left.shape[0])

    if image_size is not None and size != image_size:
        print(f"SKIP: resolusi berbeda {lf}")
        continue

    flags = (
        cv2.CALIB_CB_ADAPTIVE_THRESH +
        cv2.CALIB_CB_NORMALIZE_IMAGE
    )

    okL, cornersL = cv2.findChessboardCorners(
        left, PATTERN, flags
    )

    okR, cornersR = cv2.findChessboardCorners(
        right, PATTERN, flags
    )

    if not (okL and okR):
        print(f"SKIP: checkerboard gagal {lf}")
        continue

    cornersL = cv2.cornerSubPix(
        left, cornersL, (11, 11), (-1, -1), criteria
    )

    cornersR = cv2.cornerSubPix(
        right, cornersR, (11, 11), (-1, -1), criteria
    )

    objpts.append(objp.copy())
    ptsL.append(cornersL)
    # A symmetric grid can be detected starting at the opposite corner.
    if np.dot((cornersL[-1] - cornersL[0]).ravel(),
              (cornersR[-1] - cornersR[0]).ravel()) < 0:
        cornersR = cornersR[::-1].copy()
    ptsR.append(cornersR)

    image_size = size

    print(f"OK: {os.path.basename(lf)}")

# ============================================================
# VALIDATION
# ============================================================
print(f"\nUsable pairs: {len(objpts)}")

if len(objpts) < MIN_PAIRS:
    raise RuntimeError(
        f"Minimal {MIN_PAIRS} pasangan valid diperlukan."
    )

# ============================================================
# MONOCULAR CALIBRATION
# ============================================================
print("\nCalibrating LEFT...")
errL, K1, D1, _, _ = cv2.calibrateCamera(
    objpts, ptsL, image_size, None, None
)

print("Calibrating RIGHT...")
errR, K2, D2, _, _ = cv2.calibrateCamera(
    objpts, ptsR, image_size, None, None
)

# ============================================================
# STEREO CALIBRATION
# ============================================================
print("Calibrating stereo...")

rms, K1, D1, K2, D2, R, T, E, F = (
    cv2.stereoCalibrate(
        objpts,
        ptsL,
        ptsR,
        K1, D1,
        K2, D2,
        image_size,
        flags=cv2.CALIB_FIX_INTRINSIC,
        criteria=(
            cv2.TERM_CRITERIA_EPS +
            cv2.TERM_CRITERIA_MAX_ITER,
            100,
            1e-6
        )
    )
)

# ============================================================
# RECTIFICATION
# ============================================================
R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(
    K1, D1,
    K2, D2,
    image_size,
    R, T,
    flags=cv2.CALIB_ZERO_DISPARITY,
    alpha=0
)

mapLx, mapLy = cv2.initUndistortRectifyMap(
    K1, D1, R1, P1,
    image_size, cv2.CV_32FC1
)

mapRx, mapRy = cv2.initUndistortRectifyMap(
    K2, D2, R2, P2,
    image_size, cv2.CV_32FC1
)

# ============================================================
# SAVE CALIBRATION
# ============================================================
vertical_errors = []
for corners_l, corners_r in zip(ptsL, ptsR):
    rect_l = cv2.undistortPoints(corners_l, K1, D1, R=R1, P=P1)
    rect_r = cv2.undistortPoints(corners_r, K2, D2, R=R2, P=P2)
    vertical_errors.extend(np.abs(rect_l[:, 0, 1] - rect_r[:, 0, 1]))
vertical_median = float(np.median(vertical_errors))
if args.live and not (len(objpts) >= 15 and image_size == (1280, 720)
                      and rms <= 1.5 and vertical_median <= 1.0):
    raise SystemExit(f"Kalibrasi live belum layak: {len(objpts)} pasangan, "
                     f"ukuran {image_size}, RMS {rms:.2f} px, selisih vertikal "
                     f"{vertical_median:.2f} px. Periksa pose dan kestabilan papan.")

np.savez(
    OUTPUT_NPZ,
    image_size=np.array(image_size),
    usable_pairs=np.array(len(objpts)),
    stereo_rms=rms, median_vertical_error=vertical_median,
    K1=K1, D1=D1,
    K2=K2, D2=D2,
    R=R, T=T,
    E=E, F=F,
    R1=R1, R2=R2,
    P1=P1, P2=P2,
    Q=Q,
    mapLx=mapLx, mapLy=mapLy,
    mapRx=mapRx, mapRy=mapRy,
    roi1=np.array(roi1),
    roi2=np.array(roi2)
)

# ============================================================
# REPORT
# ============================================================
baseline = float(np.linalg.norm(T))

print("\n" + "=" * 50)
print(f"Usable pairs : {len(objpts)}")
print(f"Image size   : {image_size}")
print(f"Left RMS     : {errL:.4f} px")
print(f"Right RMS    : {errR:.4f} px")
print(f"Stereo RMS   : {rms:.4f} px")
print(f"Median selisih vertikal (data kalibrasi): {np.median(vertical_errors):.2f} px")
print(f"Baseline     : {baseline:.4f} m")
print(f"Saved        : {OUTPUT_NPZ}")
print("=" * 50)

if rms > 1.5:
    print("WARNING: Stereo RMS tinggi.")

if baseline < 0.02 or baseline > 0.15:
    print("WARNING: Baseline perlu diperiksa.")
