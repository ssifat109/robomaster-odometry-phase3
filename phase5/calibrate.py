"""Compute N1-N8 noise numbers from separate calibration records."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import stdev, mean
from estimator import relative_bearings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bearing", default="data/calibration/bearing_frames.json")
    ap.add_argument("--range", dest="range_file", default="data/calibration/range.csv")
    ap.add_argument("--travel", default="data/calibration/travel.csv")
    ap.add_argument("--output", default="data/noise.json")
    ap.add_argument("--alpha-px", type=float, help="Overrides measured camera focal value")
    ap.add_argument("--manual-range-sigma-m", type=float,
                    help="Tape fallback uncertainty in metres; requires no ToF samples and must be justified in report")
    args = ap.parse_args()
    from camera_calibration import resolve_alpha
    args.alpha_px = resolve_alpha(args.alpha_px)
    frames = json.loads(Path(args.bearing).read_text(encoding="utf-8"))
    if len(frames) < 200:
        raise ValueError("Need >=200 complete stationary halfway frames")
    rel = [relative_bearings({int(k): float(v) for k, v in f.items()}) for f in frames]
    sigma_b = max(stdev([f[tag] for f in rel]) for tag in (2, 3))
    sigma_b = max(sigma_b, math.sqrt(2) / args.alpha_px)
    if args.manual_range_sigma_m is not None:
        if args.manual_range_sigma_m <= 0:
            raise ValueError("Manual range sigma must be positive")
        biases, bias, sigma_r = {}, 0.0, args.manual_range_sigma_m
        range_source = "manual_tape_fallback"
    else:
        ranges = list(csv.DictReader(Path(args.range_file).open(newline="", encoding="utf-8")))
        grouped = {}
        for row in ranges:
            tape = float(row["tape_m"])
            grouped.setdefault(tape, []).append(float(row["reading_m"]) - tape)
        if len(grouped) != 3 or any(len(v) < 50 for v in grouped.values()):
            raise ValueError("Need 50 readings at each of exactly 3 tape distances")
        biases = {d: mean(v) for d, v in grouped.items()}
        # Use a common correction only if bias is reasonably constant across distances.
        bias = mean(biases.values())
        sigma_r = max(abs(error - bias) for values in grouped.values() for error in values)
        range_source = "tof_sensor"
    travel = list(csv.DictReader(Path(args.travel).open(newline="", encoding="utf-8")))
    if len(travel) != 3:
        raise ValueError("Need exactly 3 independent straight drives")
    differences = [float(r["tape_m"]) - float(r["odometry_m"]) for r in travel]
    sigma_s = math.sqrt(mean(v*v for v in differences))
    result = {"sigma_relative_bearing_rad": sigma_b, "sigma_range_m": sigma_r,
              "sigma_travel_m": sigma_s, "range_bias_m": bias,
              "range_source": range_source,
              "range_bias_by_tape_distance_m": biases,
              "travel_tape_minus_odometry_m": differences,
              "notes": "Manual tape fallback does not fulfill the non-camera sensor requirement." if range_source == "manual_tape_fallback" else "Check range bias variation before applying a common correction."}
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
