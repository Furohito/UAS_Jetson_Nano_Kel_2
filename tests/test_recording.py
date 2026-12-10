import csv
import tempfile
import threading
import unittest
from pathlib import Path

from src.experiment.recording import (
    TerminalRecorder, append_record, make_snapshot,
    number_or_blank, yes_no_or_blank,
)


class FakeArduino(object):
    board = object()
    pan = 95.5
    tilt = 88.25


def read_rows(path):
    with Path(path).open("r", newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class SnapshotTests(unittest.TestCase):
    def test_valid_target_and_xyz(self):
        row = make_snapshot(
            {"color": "RED"}, "-", {"X": 0.1, "Y": -0.05, "Z": 0.5},
            0.25, FakeArduino(), "SGBM valid")
        self.assertEqual(row["target"], "RED")
        self.assertEqual(row["status_target"], "terdeteksi")
        self.assertEqual(row["status_depth"], "valid")
        self.assertEqual(row["x_m"], 0.1)
        self.assertEqual(row["y_m"], -0.05)
        self.assertEqual(row["z_m"], 0.5)
        self.assertEqual(row["z_stereo_cm"], 50.0)
        self.assertEqual(row["pan_perintah_deg"], 95.5)
        self.assertEqual(row["tilt_perintah_deg"], 88.25)

    def test_no_target_uses_selected_color_and_no_xyz(self):
        row = make_snapshot(None, "GREEN", None, None, None)
        self.assertEqual(row["target"], "GREEN")
        self.assertEqual(row["status_target"], "tidak_terdeteksi")
        self.assertEqual(row["status_depth"], "tidak_valid")
        self.assertNotIn("x_m", row)
        self.assertEqual(row["pan_perintah_deg"], "")


class AppendRecordTests(unittest.TestCase):
    def test_appends_rows_and_computes_error_without_duplicate_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "hasil.csv"
            snapshot = {"target": "RED", "z_stereo_cm": 50.0}
            manual = {"jarak_aktual_z_cm": 60.0, "kena_target": "ya"}
            append_record(path, snapshot, manual)
            append_record(path, snapshot, manual)
            rows = read_rows(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["error_z_cm"], "10.0")

    def test_rejects_file_with_wrong_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            path.write_text("salah\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                append_record(path, {"target": "RED"}, {})


class ValidatorTests(unittest.TestCase):
    def test_number_or_blank(self):
        self.assertEqual(number_or_blank(""), "")
        self.assertEqual(number_or_blank(" 1,5 "), 1.5)
        self.assertEqual(number_or_blank("2", integer=True), 2)
        with self.assertRaises(ValueError):
            number_or_blank("-1")
        with self.assertRaises(ValueError):
            number_or_blank("0", integer=True)
        with self.assertRaises(ValueError):
            number_or_blank("2.5", integer=True)

    def test_yes_no_or_blank(self):
        self.assertEqual(yes_no_or_blank(" YA "), "ya")
        self.assertEqual(yes_no_or_blank(""), "")
        with self.assertRaises(ValueError):
            yes_no_or_blank("mungkin")


class TerminalRecorderTests(unittest.TestCase):
    def test_save_snapshot_does_not_ask_for_terminal_input(self):
        def reader(prompt):
            raise AssertionError("Tidak boleh meminta input")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            recorder = TerminalRecorder(path, reader=reader)
            self.assertTrue(recorder.save_snapshot({"target": "RED"}))
            self.assertEqual(read_rows(path)[0]["target"], "RED")
            self.assertEqual(read_rows(path)[0]["kena_target"], "")
            self.assertIsNone(recorder.thread)

    def test_fills_manual_fields_from_terminal_answers(self):
        answers = iter([
            "50",           # jarak aktual Z (cm)
            "tengah",       # posisi
            "",             # tinggi
            "1",            # percobaan
            "jari-jari 5 cm",
            "0.5",          # pointing error (cm)
            "ya",
            "0.2",          # waktu respons (detik)
            "lancar",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            recorder = TerminalRecorder(
                path, reader=lambda prompt: next(answers))
            snapshot = make_snapshot(
                {"color": "BLUE"}, "-", {"X": 0.0, "Y": 0.0, "Z": 0.5},
                0.1, None)
            self.assertTrue(recorder.start(snapshot))
            recorder.thread.join(timeout=5)
            self.assertFalse(recorder.thread.is_alive())
            rows = read_rows(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["target"], "BLUE")
            self.assertEqual(rows[0]["jarak_aktual_z_cm"], "50.0")
            self.assertEqual(rows[0]["error_z_cm"], "0.0")
            self.assertEqual(rows[0]["kena_target"], "ya")
            self.assertEqual(rows[0]["catatan"], "lancar")

    def test_cancelled_input_keeps_snapshot(self):
        def reader(prompt):
            raise EOFError

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            recorder = TerminalRecorder(path, reader=reader)
            self.assertTrue(recorder.start({"target": "RED"}))
            recorder.thread.join(timeout=5)
            rows = read_rows(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["target"], "RED")
            self.assertEqual(rows[0]["kena_target"], "")

    def test_snapshot_is_saved_before_terminal_input(self):
        waiting = threading.Event()
        release = threading.Event()

        def reader(prompt):
            waiting.set()
            release.wait(5)
            raise EOFError

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            recorder = TerminalRecorder(path, reader=reader)
            self.assertTrue(recorder.start({"target": "RED"}))
            try:
                self.assertTrue(waiting.wait(5))
                self.assertEqual(read_rows(path)[0]["target"], "RED")
            finally:
                release.set()
                recorder.thread.join(timeout=5)

    def test_invalid_header_reports_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            path.write_text("salah\n", encoding="utf-8")
            recorder = TerminalRecorder(path)
            self.assertFalse(recorder.start({"target": "RED"}))
            self.assertIn("Gagal", recorder.status)
            self.assertEqual(path.read_text(encoding="utf-8"), "salah\n")

    def test_second_start_rejected_while_first_is_running(self):
        def reader(prompt):
            return ""

        with tempfile.TemporaryDirectory() as tmp:
            recorder = TerminalRecorder(Path(tmp) / "hasil.csv", reader=reader)
            recorder.thread = type("Running", (), {"is_alive": lambda self: True})()
            self.assertFalse(recorder.start({"target": "RED"}))


if __name__ == "__main__":
    unittest.main()
