"""Stationary focal-length check from one tag's known square size and tape range."""
import argparse
import json
import math
import statistics
import time
from pathlib import Path

import cv2
from robot_connection import connect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera-to-tag-m", type=float, required=True,
                    help="Tape distance from camera optical centre to Tag 1 plane")
    ap.add_argument("--black-square-m", type=float, default=.14)
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--conn-type", choices=("ap", "sta"), default="ap")
    ap.add_argument("--output", default="data/calibration/camera_focal_check.json")
    args = ap.parse_args()
    if args.camera_to_tag_m <= 0 or args.black_square_m <= 0:
        ap.error("Distances must be positive")
    detector = cv2.aruco.ArucoDetector(
        cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11),
        cv2.aruco.DetectorParameters())
    samples = []
    bot = connect(args.conn_type)
    try:
        bot.camera.start_video_stream(display=False, resolution="720p")
        deadline = time.monotonic() + 30
        while len(samples) < args.frames and time.monotonic() < deadline:
            frame = bot.camera.read_cv2_image(timeout=1, strategy="newest")
            if frame is None:
                continue
            corners, ids, _ = detector.detectMarkers(frame)
            if ids is None or 1 not in ids.flatten():
                continue
            idx = list(ids.flatten()).index(1)
            points = corners[idx].reshape(4, 2)
            top = math.dist(points[0], points[1])
            bottom = math.dist(points[2], points[3])
            left = math.dist(points[0], points[3])
            right = math.dist(points[1], points[2])
            width_px = (top + bottom) / 2
            height_px = (left + right) / 2
            samples.append({"width_px": width_px, "height_px": height_px,
                            "alpha_estimate_px": width_px * args.camera_to_tag_m / args.black_square_m,
                            "image_width_px": frame.shape[1]})
    finally:
        try:
            bot.camera.stop_video_stream()
        finally:
            bot.close()
    if len(samples) < 10:
        raise RuntimeError(f"Only {len(samples)} Tag 1 detections; check lighting and orientation")
    estimates = [x["alpha_estimate_px"] for x in samples]
    widths = [x["width_px"] for x in samples]
    heights = [x["height_px"] for x in samples]
    result = {"camera_to_tag_m": args.camera_to_tag_m,
              "black_square_m": args.black_square_m,
              "frames": len(samples),
              "median_width_px": statistics.median(widths),
              "median_height_px": statistics.median(heights),
              "alpha_median_px": statistics.median(estimates),
              "alpha_std_px": statistics.stdev(estimates),
              "note": "Independent single-tag size check; perspective tilt and lens distortion can bias the estimate."}
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
