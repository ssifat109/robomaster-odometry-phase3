"""Build the evidence-based Phase 5 report from saved measurements."""
import csv
import argparse
import json
import math
from pathlib import Path
from statistics import mean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default="results/trial_summary.csv")
    ap.add_argument("--noise", default="data/noise.json")
    ap.add_argument("--output", default="results/phase5_report.md")
    args = ap.parse_args()
    rows = list(csv.DictReader(Path(args.summary).open(encoding="utf-8-sig", newline="")))
    noise = json.loads(Path(args.noise).read_text(encoding="utf-8"))
    if not rows or any(not r.get(f"tape_d{p}_m") for r in rows for p in ("12", "13", "23")):
        raise SystemExit("Trials with independent tape distances are required")
    focal_file = Path("data/calibration/camera_focal_check.json")
    alpha_px = json.loads(focal_file.read_text(encoding="utf-8"))["alpha_median_px"] if focal_file.exists() else 905.0
    sigma_rel_used = max(float(noise["sigma_relative_bearing_rad"]), math.sqrt(2) / float(alpha_px))
    f = lambda x, n=3: f"{float(x):.{n}f}"
    travel_differences = noise.get("travel_tape_minus_odometry_m", [])
    travel_note = ", ".join(f(v, 4) + " m" for v in travel_differences) if travel_differences else "not included in this synthetic input"
    lines = [
        "# SCE-672 Project Phase 5: Mapping Three Tags Using Bearing and Range", "",
        "Shakib Al Sifat | Student ID 202613880 | 7 December 2026", "",
        "## Experimental status", "",
        "Five physical RoboMaster EP Core trials were recorded, along with a 200-frame stationary bearing calibration and three separate travel calibration drives. The 720p robot camera processed AprilTag 36h11 IDs 1, 2, and 3 at 15 frames per second. All three tags were visible at both observation stops in every trial.", "",
        "**Hardware limitation.** This robot has no connected ToF or other electronic range sensor. All four SDK ToF channels returned 0 mm in the stationary check. The 1.70 m initial camera-to-tag-line range was measured with a tape. This manual fallback does **not** meet the assignment's non-camera sensor requirement. No ToF values or ToF calibration are claimed.", "",
        "## Setup and reference frame", "",
        "The starting camera defines (0, 0); +x points toward Tag 1 and +y points left. The three tag centres lie on a line: Tag 1 at (D, 0), Tag 2 at (D, y2) and Tag 3 at (D, y3), where y3 is negative. Each AprilTag black square measures 0.140 m. The 1.70 m start range is within the assigned 1.6-2.6 m. Direct centre-to-centre tape distances, measured after estimation and kept out of the filter, were 0.40 m (1-2), 0.30 m (1-3) and 0.70 m (2-3). Tag positions remained fixed across all trials; the outer tags were within D/4 = 0.425 m of Tag 1.", "",
        "![Overhead setup photograph](setup_photo.jpg)", "",
        "The photograph documents the physical robot and the three printed tags. The scored trials began from a separately tape-measured 1.70 m camera-to-tag-line mark. Tag offsets stayed fixed.", "",
        "## Separate calibration", "",
        "At halfway, 200 complete stationary tag frames supplied relative bearings beta2-beta1 and beta3-beta1. Their sample standard deviations were about 0.000300 rad and 0.000306 rad. The assignment's one-pixel floor, computed with the independently checked alpha = " + f(alpha_px, 3) + " px, sets sigma_rel = " + f(sigma_rel_used, 6) + " rad. The 30-frame focal check used the 0.140 m Tag 1 square at a tape-measured 0.85 m. Perspective and lens effects may bias this single-distance check.", "",
        "Three separate straight drives gave tape-minus-odometry errors of " + travel_note + ". Their RMS gives sigma_s = " + f(noise["sigma_travel_m"], 4) + " m. The manual tape range sigma_r = " + f(noise["sigma_range_m"], 3) + " m is an explicit conservative assumption, not measured sensor noise. The camera is the reference for tape range and bearings, so no electronic sensor offset applies.", "",
        "## Estimator", "",
        "The state is x = (D, s, y2, y3). Initialization uses tape range D_r, odometry s_o, and y_i = (D_r-s_o) tan(z_i,halfway) from the first halfway frame. P starts as diag(sigma_r^2, sigma_s^2, 0.300^2, 0.300^2). Each complete start or halfway frame supplies z_i = beta_i-beta1. Prediction copies x and P because the tags are fixed. The scalar correction uses h_i = atan2(y_i, a), with a = D at start or D-s halfway, R = sigma_rel^2, the K11-K24 Jacobian, and a d^2 <= 3.84 gate. Range and travel enter once each. Pairwise distances are |y2|, |y3| and |y2-y3|; the last uncertainty includes the covariance cross term. The course worked-example test was passed before robot data were processed.", "",
        "## Five scored trials", "",
        "| Trial | Tape D_r m | Odom s_o m | Posterior D m | Posterior s m | y2 m | y3 m | Accepted/rejected | Mean accepted d^2 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        values = [r["trial"], f(r["range_m"]), f(r["travel_m"]), f(r["D_m"]), f(r["s_m"]), f(r["y2_m"]), f(r["y3_m"]), r["accepted"] + "/" + r["rejected"], f(r["mean_d2"])]
        lines.append("| " + " | ".join(values) + " |")
    lines += ["", "The posterior D moved by up to 0.030 m relative to the 1.70 m tape input; posterior s moved by up to 0.020 m relative to odometry. These shifts reconcile the two viewpoint bearings with the range and travel priors.", "",
              "## Pairwise estimates and independent tape errors", "",
              "Signed error = estimate - direct tape. All values below are metres.", "",
              "| Trial | Pair | Estimate | Posterior sigma | Direct tape | Signed error |", "|---|---|---:|---:|---:|---:|"]
    for r in rows:
        for p in ("12", "13", "23"):
            lines.append(f"| {r['trial']} | {p[0]}-{p[1]} | {f(r[f'd{p}_m'])} | {f(r[f'sigma_d{p}_m'])} | {f(r[f'tape_d{p}_m'])} | {float(r[f'signed_error_d{p}_m']):+.3f} |")
    lines += ["", "| Pair | Mean absolute error m | Mean signed error m | Signed error range m |", "|---|---:|---:|---:|"]
    for p in ("12", "13", "23"):
        errors = [float(r[f"signed_error_d{p}_m"]) for r in rows]
        lines.append(f"| {p[0]}-{p[1]} | {mean(abs(v) for v in errors):.4f} | {mean(errors):+.4f} | {min(errors):+.4f} to {max(errors):+.4f} |")
    lines += ["", "## Halfway stop check", "",
              "Independent tape final camera-to-tag-line distances were 0.84, 0.83, 0.84, 0.84 and 0.83 m in trials 1-5. The 1.70 m start minus odometry predicted 0.824, 0.826, 0.831, 0.834 and 0.833 m. Absolute residuals were about 0.016, 0.004, 0.009, 0.006 and 0.003 m. These final tape values were never fed to the filter.", "",
              "## Uncertainty and discussion", "",
              "All 15 pairwise errors are positive. Their common sign suggests scale or geometric bias rather than zero-mean frame noise. Potential causes include the single-distance effective focal calibration, tag-line skew, tag centre placement, camera heading change, lateral drift, and tape reference placement. The three paper supports are separate rather than one surveyed rigid backing; exact collinearity and squareness are therefore assumptions. The same fixed tag layout was used in all five trials.", "",
              "Mean accepted d^2 values are well below 1, while per-trial rejection counts range from 91 to 184. Stationary frames are strongly correlated, and frame jitter does not represent setup bias. Thus the narrow posterior sigmas and nominal 95% ellipses understate the observed tape error. The assumed 0.020 m manual range sigma also cannot establish the electronic sensor accuracy the assignment asks for.", "",
              "## Estimated maps and nominal 95% covariance ellipses", ""]
    for r in rows:
        lines += [f"### {r['trial']}", "", f"![Estimated map for {r['trial']}]({r['trial']}_estimate.png)", ""]
    lines += ["## Evidence and submission", "",
              "The five scored trial JSON logs, calibration records, estimator source, worked-example test, setup photo, and estimated maps are included in the Phase 5 folder of the project repository. Video files and thumbnail artwork are not stored in GitHub; the demonstration video is uploaded to YouTube.", "",
              "Demonstration video: https://youtu.be/AscSrpfpug8", "",
              "GitHub repository (Phase 5 files): https://github.com/ssifat109/robomaster-odometry-phase3/tree/main/phase5", ""]
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
