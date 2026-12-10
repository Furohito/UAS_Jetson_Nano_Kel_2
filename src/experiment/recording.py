"""Pencatatan CSV hasil uji; input manusia tidak diperkirakan otomatis."""
import csv
import math
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path


FIELDS = (
    "waktu_lokal", "target", "status_target", "status_depth", "keterangan_depth",
    "umur_depth_s", "x_m", "y_m", "z_m", "z_stereo_cm",
    "pan_perintah_deg", "tilt_perintah_deg",
    "jarak_aktual_z_cm", "error_z_cm", "posisi", "tinggi",
    "percobaan", "batas_area_target", "pointing_error_cm",
    "kena_target", "waktu_respons_s", "catatan",
)


def number_or_blank(text, integer=False):
    text = text.strip().replace(",", ".")
    if not text:
        return ""
    value = float(text)
    if not math.isfinite(value) or value < 0 or (integer and (not value.is_integer() or value < 1)):
        raise ValueError("Masukkan angka nonnegatif yang valid" +
                         (" dan nomor percobaan minimal 1." if integer else "."))
    return int(value) if integer else value


def yes_no_or_blank(text):
    value = text.strip().lower()
    if value in ("", "ya", "tidak"):
        return value
    raise ValueError("Isi ya, tidak, atau kosongkan.")


def make_snapshot(target, selected_color, xyz, age, arduino, depth_detail=""):
    """Salin hanya data yang sudah divalidasi pada frame saat tombol S."""
    connected = arduino is not None and arduino.board is not None
    row = {
        "waktu_lokal": datetime.now().isoformat(timespec="seconds"),
        "target": target["color"] if target else (selected_color if selected_color != "-" else ""),
        "status_target": "terdeteksi" if target else "tidak_terdeteksi",
        "status_depth": "valid" if xyz is not None else "tidak_valid",
        "keterangan_depth": depth_detail,
        "umur_depth_s": round(age, 3) if xyz is not None else "",
        "pan_perintah_deg": round(arduino.pan, 2) if connected else "",
        "tilt_perintah_deg": round(arduino.tilt, 2) if connected else "",
    }
    if xyz is not None:
        row.update({"x_m": xyz["X"], "y_m": xyz["Y"], "z_m": xyz["Z"],
                    "z_stereo_cm": xyz["Z"] * 100.0})
    return row


def append_record(path, snapshot, manual):
    row = dict(snapshot)
    row.update(manual)
    actual = row.get("jarak_aktual_z_cm", "")
    stereo = row.get("z_stereo_cm", "")
    row["error_z_cm"] = (abs(stereo - actual)
                         if actual != "" and stereo != "" else "")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    row_index = 0
    if path.exists() and path.stat().st_size:
        with path.open("r", newline="", encoding="utf-8") as existing:
            reader = csv.reader(existing)
            if next(reader, None) != list(FIELDS):
                raise ValueError("Header CSV tidak sesuai; gunakan file lain.")
            row_index = sum(1 for _ in reader)
    needs_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="raise")
        if needs_header:
            writer.writeheader()
        writer.writerow(row)
    return row_index


def update_record(path, index, snapshot, manual):
    """Lengkapi baris snapshot yang sudah tersimpan tanpa menambah baris baru."""
    path = Path(path)
    with path.open("r", newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Header CSV berubah; snapshot tetap tersimpan.")
        rows = list(reader)
    if index >= len(rows):
        raise ValueError("Baris snapshot tidak ditemukan.")
    row = rows[index]
    if any(row.get(key, "") != str(value) for key, value in snapshot.items()):
        raise ValueError("Baris snapshot berubah; tidak menimpa data.")
    row.update(manual)
    actual = manual.get("jarak_aktual_z_cm", "")
    stereo = snapshot.get("z_stereo_cm", "")
    row["error_z_cm"] = abs(stereo - actual) if actual != "" and stereo != "" else ""
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", newline="", encoding="utf-8",
                                         dir=str(path.parent), delete=False) as stream:
            temp_path = stream.name
            writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="raise")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_path, str(path))
    finally:
        if temp_path is not None and os.path.exists(temp_path):
            os.unlink(temp_path)


class TerminalRecorder:
    """Input di thread terpisah agar loop kamera tidak menunggu terminal."""
    def __init__(self, path, reader=input):
        self.path = Path(path).resolve()
        self.reader = reader
        self.thread = None
        self.status = "Siap: tekan S untuk simpan"

    def save_snapshot(self, snapshot):
        """Simpan snapshot tanpa meminta input terminal."""
        if self.thread is not None and self.thread.is_alive():
            self.status = "Isi terminal dulu; simpan belum tersedia"
            print("[CSV] Pengisian sebelumnya belum selesai.", flush=True)
            return False
        try:
            append_record(self.path, dict(snapshot), {})
        except Exception as exc:
            self.status = "Gagal menyimpan; lihat terminal"
            print("[CSV] Gagal menyimpan {}: {}".format(self.path, exc), flush=True)
            return False
        self.status = "Snapshot tersimpan di output/hasil_pengujian.csv"
        print("[CSV] Snapshot tersimpan: {}".format(self.path), flush=True)
        return True

    def start(self, snapshot):
        if self.thread is not None and self.thread.is_alive():
            self.status = "Isi terminal dulu; S belum tersedia"
            print("[CSV] Pengisian sebelumnya belum selesai.", flush=True)
            return False
        snapshot = dict(snapshot)
        try:
            index = append_record(self.path, snapshot, {})
        except Exception as exc:
            self.status = "Gagal menyimpan; lihat terminal"
            print("[CSV] Gagal menyimpan {}: {}".format(self.path, exc), flush=True)
            return False
        self.status = "Snapshot tersimpan; isi terminal"
        print("[CSV] Snapshot tersimpan: {}".format(self.path), flush=True)
        self.thread = threading.Thread(target=self._record, args=(snapshot, index))
        self.thread.daemon = True
        self.thread.start()
        return True

    def _ask(self, prompt, parser=None):
        while True:
            value = self.reader(prompt).strip()
            try:
                return parser(value) if parser else value
            except ValueError as exc:
                print("[CSV] {}".format(exc), flush=True)

    def _record(self, snapshot, index):
        try:
            print("\n[CSV] Isi di terminal. Enter untuk data belum diukur.", flush=True)
            print("[CSV] Jarak aktual adalah Z sepanjang sumbu kamera, bukan jarak miring.", flush=True)
            data = {
                "jarak_aktual_z_cm": self._ask("Jarak aktual Z (cm): ", number_or_blank),
                "posisi": self._ask("Posisi (kiri/tengah/kanan): "),
                "tinggi": self._ask("Ketinggian target (label atau cm): "),
                "percobaan": self._ask("Nomor percobaan: ", lambda s: number_or_blank(s, integer=True)),
                "batas_area_target": self._ask("Definisi area kena target: "),
                "pointing_error_cm": self._ask("Pointing error terukur (cm): ", number_or_blank),
                "kena_target": self._ask("Titik masuk area target? (ya/tidak): ", yes_no_or_blank),
                "waktu_respons_s": self._ask("Waktu respons terukur (detik): ", number_or_blank),
                "catatan": self._ask("Catatan: "),
            }
            update_record(self.path, index, snapshot, data)
            self.status = "Data lengkap tersimpan"
            print("[CSV] Data lengkap tersimpan: {}".format(self.path), flush=True)
        except (EOFError, KeyboardInterrupt):
            self.status = "Snapshot tersimpan; input dibatalkan"
            print("\n[CSV] Input dibatalkan; snapshot tetap tersimpan: {}".format(self.path), flush=True)
        except Exception as exc:
            self.status = "Snapshot tersimpan; input gagal"
            print("\n[CSV] Gagal melengkapi data; snapshot tetap tersimpan: {}".format(exc), flush=True)
