"""Analyze all saved trials; truth is read only after estimation."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from estimator import estimate, relative_bearings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", default="data/trials")
    ap.add_argument("--noise", default="data/noise.json")
    ap.add_argument("--truth", default="data/tape_distances.csv")
    ap.add_argument("--output", default="results")
    args = ap.parse_args()
    noise = json.loads(Path(args.noise).read_text(encoding="utf-8"))
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(Path(args.trials).glob("trial_*.json")):
        trial = json.loads(path.read_text(encoding="utf-8"))
        result = estimate(trial, noise)
        (output / f"{path.stem}_estimate.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        row = {"trial": path.stem, "range_m": trial["range_m"], "travel_m": trial["travel_m"],
               "D_m": result["state"][0], "s_m": result["state"][1],
               "y2_m": result["state"][2], "y3_m": result["state"][3],
               "accepted": result["accepted"], "rejected": result["rejected"],
               "mean_d2": result["mean_accepted_d2"]}
        for pair, item in result["distances"].items():
            row[f"d{pair}_m"] = item["estimate_m"]
            row[f"sigma_d{pair}_m"] = item["sigma_m"]
        rows.append(row)
        print(path.stem, "D/s/y2/y3", np.round(result["state"], 3),
              "distances", {k: round(v["estimate_m"], 3) for k, v in result["distances"].items()},
              "accepted/rejected", result["accepted"], result["rejected"])
    if not rows:
        raise SystemExit("No trial_*.json files found")
    truth_path = Path(args.truth)
    if truth_path.exists():
        truth = {r["trial"]: r for r in csv.DictReader(truth_path.open(newline="", encoding="utf-8"))}
        for row in rows:
            if row["trial"] in truth:
                for pair in ("12", "13", "23"):
                    measured = float(truth[row["trial"]][f"d{pair}_m"])
                    row[f"tape_d{pair}_m"] = measured
                    row[f"signed_error_d{pair}_m"] = row[f"d{pair}_m"] - measured
                    row[f"absolute_error_d{pair}_m"] = abs(row[f"signed_error_d{pair}_m"])
    with (output / "trial_summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)
    for pair in ("12", "13", "23"):
        signed = [r[f"signed_error_d{pair}_m"] for r in rows if f"signed_error_d{pair}_m" in r]
        if signed:
            print(f"d{pair}: mean absolute error {np.mean(np.abs(signed)):.4f} m; signed mean {np.mean(signed):+.4f} m; range {min(signed):+.4f} to {max(signed):+.4f} m")


if __name__ == "__main__":
    main()
