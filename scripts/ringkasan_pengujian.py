"""Ringkasan dari CSV percobaan, tanpa menganggap data kosong sebagai gagal."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

from src import config
from src.experiment.recording import FIELDS, number_or_blank

MIN_TARGET_COUNT = 3
MIN_SUCCESS_RATE_PCT = 80.0


def summarize(rows):
    result = {"total": 0, "depth_valid": 0, "depth_invalid": 0,
              "error_count": 0, "error_mean_cm": None,
              "pointing_count": 0, "success_count": 0,
              "pointing_unrecorded": 0, "success_rate_pct": None,
              "pointing_error_count": 0, "pointing_error_mean_cm": None}
    errors = []
    pointing_errors = []
    for row in rows:
        result["total"] += 1
        if row.get("status_depth") == "valid":
            result["depth_valid"] += 1
            value = number_or_blank(row.get("error_z_cm", ""))
            if value != "":
                errors.append(value)
        else:
            result["depth_invalid"] += 1
        outcome = row.get("kena_target", "").strip().lower()
        if outcome in ("ya", "tidak"):
            result["pointing_count"] += 1
            if outcome == "ya":
                result["success_count"] += 1
        else:
            result["pointing_unrecorded"] += 1
        pointing = number_or_blank(row.get("pointing_error_cm") or "")
        if pointing != "":
            pointing_errors.append(pointing)
    result["error_count"] = len(errors)
    if errors:
        result["error_mean_cm"] = sum(errors) / len(errors)
    result["pointing_error_count"] = len(pointing_errors)
    if pointing_errors:
        result["pointing_error_mean_cm"] = (
            sum(pointing_errors) / len(pointing_errors))
    if result["pointing_count"]:
        result["success_rate_pct"] = 100.0 * result["success_count"] / result["pointing_count"]
    return result


def evaluate_criteria(rows):
    """Penilaian kriteria yang dapat diperiksa langsung dari CSV.

    Data kosong tidak pernah dinilai lulus: target harus tercatat
    >= MIN_TARGET_COUNT dan success rate harus mencapai
    MIN_SUCCESS_RATE_PCT dari percobaan pointing yang tercatat.
    """
    rows = list(rows)
    summary = summarize(rows)
    targets = sorted({(row.get("target") or "").strip() for row in rows} - {""})
    rate = summary["success_rate_pct"]
    return {
        "targets": targets,
        "target_count": len(targets),
        "targets_ok": len(targets) >= MIN_TARGET_COUNT,
        "success_rate_pct": rate,
        "success_ok": rate is not None and rate >= MIN_SUCCESS_RATE_PCT,
    }


def _group_sort_key(name):
    try:
        return (0, float(name), name)
    except (TypeError, ValueError):
        return (1, 0.0, name)


def summarize_by(rows, field, empty_label):
    """Ringkasan per nilai field; field kosong dikelompokkan tersendiri."""
    groups = defaultdict(list)
    for row in rows:
        name = (row.get(field) or "").strip() or empty_label
        groups[name].append(row)
    return {name: summarize(groups[name])
            for name in sorted(groups, key=_group_sort_key)}


def analyze_by_distance(rows):
    """Ringkasan per jarak aktual Z untuk analisis jarak-error-pointing."""
    return summarize_by(rows, "jarak_aktual_z_cm", "(jarak tidak dicatat)")


def main():
    parser = argparse.ArgumentParser(description="Ringkasan percobaan CSV.")
    parser.add_argument("csv", nargs="?", default=str(config.PROJECT_ROOT / "output" / "hasil_pengujian.csv"))
    args = parser.parse_args()
    with Path(args.csv).open("r", newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Header CSV tidak sesuai format hasil pengujian.")
        rows = list(reader)
    groups = defaultdict(list)
    for row in rows:
        groups[row.get("target") or "(target tidak dicatat)"].append(row)
    for name, records in [("SEMUA", rows)] + sorted(groups.items()):
        result = summarize(records)
        print("{}: percobaan={total}, depth valid={depth_valid}, depth tidak valid={depth_invalid}, "
              "error valid={error_count}, rata-rata error cm={error_mean_cm}, "
              "pointing tercatat={pointing_count}, kena={success_count}, "
              "belum dicatat={pointing_unrecorded}, success rate %={success_rate_pct}, "
              "rata-rata pointing error cm={pointing_error_mean_cm}".format(name, **result))
    criteria = evaluate_criteria(rows)
    criteria_text = dict(criteria)
    criteria_text["targets"] = ", ".join(criteria["targets"]) or "-"
    print("KRITERIA: target berbeda={target_count} ({targets}) minimal {minimum} -> {targets_status} | "
          "success rate %={success_rate_pct} minimal {minimum_rate} -> {success_status}".format(
              minimum=MIN_TARGET_COUNT, minimum_rate=MIN_SUCCESS_RATE_PCT,
              targets_status="LULUS" if criteria["targets_ok"] else "BELUM",
              success_status="LULUS" if criteria["success_ok"] else "BELUM",
              **criteria_text))
    print("ANALISIS PER JARAK AKTUAL Z (cm):")
    for name, result in analyze_by_distance(rows).items():
        print("  jarak={name}: percobaan={total}, rata-rata error cm={error_mean_cm}, "
              "rata-rata pointing error cm={pointing_error_mean_cm}, "
              "pointing tercatat={pointing_count}, success rate %={success_rate_pct}".format(
                  name=name, **result))


if __name__ == "__main__":
    main()
