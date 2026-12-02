
import argparse
import tempfile
import cv2
import numpy as np
import os
import time
import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst

# ============================================================
# CONFIGURATION
# ============================================================
W, H = 1280, 720
FRAMERATE = "30/1"

FLIP_LEFT = True
FLIP_RIGHT = True

PREVIEW_SCALE = 0.40

POSES = (
    "Papan di tengah, jarak sedang", "Di tengah, lebih dekat", "Di tengah, lebih jauh",
    "Geser ke kiri", "Geser ke kanan", "Geser ke atas", "Geser ke bawah",
    "Geser ke kiri atas", "Geser ke kanan atas", "Geser ke kiri bawah", "Geser ke kanan bawah",
    "Dekatkan tepi kiri sedikit", "Tambah kemiringan tepi kiri",
    "Dekatkan tepi kanan sedikit", "Tambah kemiringan tepi kanan",
    "Dekatkan tepi atas sedikit", "Tambah kemiringan tepi atas",
    "Dekatkan tepi bawah sedikit", "Tambah kemiringan tepi bawah",
    "Di kiri, putar searah jarum jam", "Di kiri, putar berlawanan",
    "Di kanan, putar searah jarum jam", "Di kanan, putar berlawanan",
    "Di tengah lebih dekat, putar searah", "Di tengah lebih dekat, putar berlawanan",
)
PATTERN = (7, 9)

Gst.init(None)


# ============================================================
# CAMERA PIPELINE
# ============================================================
def build_pipeline(sensor, do_flip):

    flip = "nvvidconv flip-method=2" if do_flip else "nvvidconv"

    pipeline = (
        f"nvarguscamerasrc sensor-id={sensor} ! "
        f"video/x-raw(memory:NVMM),width={W},height={H},"
        f"framerate={FRAMERATE},format=NV12 ! "
        f"{flip} ! "
        "video/x-raw,format=BGRx ! "
        "videoconvert ! video/x-raw,format=BGR ! "
        "appsink name=sink emit-signals=true "
        "max-buffers=1 drop=true sync=false"
    )

    return pipeline


# ============================================================
# CAMERA CLASS
# ============================================================
class Camera:

    def __init__(self, sensor, do_flip, timeout=10):

        self.frame = None

        self.pipeline = Gst.parse_launch(
            build_pipeline(sensor, do_flip)
        )

        self.sink = self.pipeline.get_by_name("sink")
        self.sink.connect("new-sample", self._on_sample)

        self.pipeline.set_state(Gst.State.PLAYING)

        start = time.time()

        while self.frame is None:

            if time.time() - start > timeout:
                self.close()

                raise RuntimeError(
                    f"Sensor {sensor}: tidak menerima frame."
                )

            time.sleep(0.05)

    def _on_sample(self, sink):

        sample = sink.emit("pull-sample")

        if sample is None:
            return Gst.FlowReturn.ERROR

        buf = sample.get_buffer()
        caps = sample.get_caps().get_structure(0)

        w = caps.get_value("width")
        h = caps.get_value("height")

        ok, info = buf.map(Gst.MapFlags.READ)

        if ok:

            try:

                frame = np.ndarray(
                    (h, w, 3),
                    dtype=np.uint8,
                    buffer=info.data
                ).copy()

                self.frame = frame

            finally:
                buf.unmap(info)

        return Gst.FlowReturn.OK

    def read(self):

        if self.frame is None:
            return None

        # Callback publishes a new owned array; it never edits a published frame.
        return self.frame

    def close(self):

        self.pipeline.set_state(Gst.State.NULL)


# ============================================================
# VALIDATE FRAME
# ============================================================
def validate_frame(frame, name):

    if frame is None:
        raise RuntimeError(f"{name}: frame kosong.")

    if frame.shape[:2] != (H, W):

        raise RuntimeError(
            f"{name}: resolusi tidak sesuai {frame.shape[:2]}"
        )

    if np.mean(frame) < 1:

        raise RuntimeError(
            f"{name}: frame kemungkinan hitam seluruhnya."
        )

    return True


# ============================================================
# MAIN
# ============================================================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("kalibrasi", "ukur"), nargs="?", default="kalibrasi")
    parser.add_argument("--output", help="Folder baru untuk pasangan gambar")
    args = parser.parse_args()
    calibration = args.mode == "kalibrasi"
    target = len(POSES) if calibration else 1
    parent = "pairs" if calibration else "pengukuran"
    if args.output:
        output_dir = args.output
        os.makedirs(output_dir)
    else:
        os.makedirs(parent, exist_ok=True)
        output_dir = tempfile.mkdtemp(prefix="sesi_", dir=parent)
    print(f"Folder hasil: {output_dir}")
    status = "SPACE: ambil pasangan | Q: keluar"
    title = "Sensor 1 (kanan) | Sensor 0 (kiri)"

    print("=" * 50)
    print("STEREO CAMERA CAPTURE")
    print("=" * 50)

    print(f"Resolution : {W}x{H}")
    print(f"Flip : {FLIP_LEFT}/{FLIP_RIGHT}")
    print(f"Target pairs : {target}")

    print()
    print("SPACE = Capture")
    print("Q     = Quit")
    print()

    left = None
    right = None
    count = 0

    try:

        # ----------------------------------------------------
        # OPEN LEFT CAMERA
        # ----------------------------------------------------
        print("Opening LEFT camera...")

        left = Camera(
            sensor=0,
            do_flip=FLIP_LEFT
        )

        # ----------------------------------------------------
        # OPEN RIGHT CAMERA
        # ----------------------------------------------------
        print("Opening RIGHT camera...")

        right = Camera(
            sensor=1,
            do_flip=FLIP_RIGHT
        )

        print("Both cameras ready.")

        # ----------------------------------------------------
        # CONTINUOUS PREVIEW
        # ----------------------------------------------------
        while count < target:

            im1 = left.read()
            im2 = right.read()

            if im1 is None or im2 is None:
                continue

            # Resize preview
            preview_l = cv2.resize(
                im1,
                None,
                fx=PREVIEW_SCALE,
                fy=PREVIEW_SCALE
            )

            preview_r = cv2.resize(
                im2,
                None,
                fx=PREVIEW_SCALE,
                fy=PREVIEW_SCALE
            )

            # Add camera labels
            cv2.putText(
                preview_l,
                "Sensor 0 - kiri",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            cv2.putText(
                preview_r,
                "Sensor 1 - kanan",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # Combine both cameras
            for panel in (preview_r, preview_l):
                h, w = panel.shape[:2]
                cv2.drawMarker(panel, (w // 2, h // 2), (0, 255, 255),
                               cv2.MARKER_CROSS, 15, 2)
            stereo_preview = cv2.copyMakeBorder(
                np.hstack((preview_r, preview_l)), 0, 82, 0, 0,
                cv2.BORDER_CONSTANT, value=(25, 25, 25))
            instruction = POSES[count] if calibration else "Arahkan tengah ke objek bertekstur"
            hint = ("Pola 7x9 harus utuh di kedua panel. Tahan papan diam."
                    if calibration else "Penuhi area tengah dengan permukaan objek. Tahan objek diam.")
            for i, text in enumerate((f"{count + 1}/{target}: {instruction}", hint, status)):
                cv2.putText(stereo_preview, text, (12, preview_r.shape[0] + 22 + 25*i),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.57, (230, 230, 230), 1, cv2.LINE_AA)

            # Show both cameras in ONE window
            cv2.imshow(
                title,
                stereo_preview
            )

            # Keyboard control
            key = cv2.waitKey(1) & 0xFF

            # ------------------------------------------------
            # QUIT
            # ------------------------------------------------
            if key == ord("q"):

                print("Capture stopped.")
                break

            # ------------------------------------------------
            # CAPTURE
            # ------------------------------------------------
            elif key == ord(" "):

                validate_frame(im1, "LEFT")
                validate_frame(im2, "RIGHT")
                if calibration:
                    missing = []
                    for sensor, image in enumerate((im1, im2)):
                        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                        found, _ = cv2.findChessboardCorners(gray, PATTERN)
                        if not found:
                            missing.append(str(sensor))
                    if missing:
                        status = f"Sensor {', '.join(missing)}: pola tidak lengkap/kurang jelas. Ulangi SPACE."
                        continue

                left_path = os.path.join(
                    output_dir,
                    f"left_{count:02d}.png"
                )

                right_path = os.path.join(
                    output_dir,
                    f"right_{count:02d}.png"
                )

                ok1 = cv2.imwrite(
                    left_path,
                    im1
                )

                ok2 = cv2.imwrite(
                    right_path,
                    im2
                )

                if not (ok1 and ok2):

                    for path in (left_path, right_path):
                        if os.path.exists(path):
                            os.remove(path)
                    raise RuntimeError(
                        "Gagal menyimpan pasangan gambar."
                    )

                count += 1
                status = f"Pasangan {count} tersimpan | SPACE: ambil | Q: keluar"

                print(
                    f"Captured pair {count}/{target}"
                )

                if count == target:
                    cv2.putText(
                        stereo_preview,
                        f"{count}/{target} tersimpan - tekan tombol untuk tutup",
                        (20, 75),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )
                    cv2.imshow(
                        title,
                        stereo_preview
                    )
                    print("Preview pasangan terakhir: tekan tombol apa saja untuk menutup.")
                    cv2.waitKey(0)

        print()
        print(f"Total captured pairs: {count}")
        if calibration and count >= 12:
            print(f'Kalibrasi: python3 calibrate_stereo.py "{output_dir}"')
        elif not calibration and count:
            print(f'Ukur: python3 measure_depth.py "{output_dir}"')

    except KeyboardInterrupt:

        print("Capture interrupted.")

    finally:

        if left is not None:
            left.close()

        if right is not None:
            right.close()

        cv2.destroyAllWindows()

        print("Camera closed.")


# ============================================================
# EXECUTION
# ============================================================
if __name__ == "__main__":
    main()
