"""Collect stationary calibration frames or 50 ToF readings per tape distance."""
import argparse
import csv
import json
import math
import threading
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("bearing", "range"))
    ap.add_argument("--tape-m", type=float, help="Required for range mode")
    ap.add_argument("--output", help="Defaults to standard calibration path")
    ap.add_argument("--conn-type", default="ap", choices=("ap", "sta"))
    ap.add_argument("--alpha-px", type=float, help="Overrides measured camera focal value")
    ap.add_argument("--detector", choices=("apriltag", "dji"), default="apriltag")
    ap.add_argument("--tof-index", type=int, choices=range(4), default=0,
                    help="SDK ToF channel facing the board")
    args = ap.parse_args()
    from camera_calibration import resolve_alpha
    args.alpha_px = resolve_alpha(args.alpha_px)
    if args.mode == "range" and args.tape_m is None:
        ap.error("--tape-m required in range mode")
    from robot_connection import connect
    lock = threading.Lock()
    samples = []
    april_reader = None
    bot = connect(args.conn_type)
    try:
        if args.mode == "bearing":
            def callback(items):
                angles = {}
                for u, _v, _w, _h, marker in items:
                    try:
                        tag = int(marker)
                    except (ValueError, TypeError):
                        continue
                    if tag in (1, 2, 3):
                        angles[str(tag)] = math.atan((.5-u)*1280/args.alpha_px)
                if len(angles) == 3:
                    with lock:
                        samples.append(angles)
            bot.camera.start_video_stream(display=False, resolution="720p")
            if args.detector == "dji":
                bot.vision.sub_detect_info(name="marker", color="red", callback=callback)
            else:
                from apriltag_camera import AprilTagCamera
                april_reader = AprilTagCamera(bot.camera, args.alpha_px)
                april_reader.start()
            target = 200
            output = Path(args.output or "data/calibration/bearing_frames.json")
        else:
            def callback(values):
                if values:
                    measured_mm = float(values[args.tof_index])
                    if 100 <= measured_mm <= 10000:
                        with lock:
                            samples.append(measured_mm / 1000)
            bot.sensor.sub_distance(freq=10, callback=callback)
            target = 50
            output = Path(args.output or "data/calibration/range.csv")
        print("Keep the robot stationary. Bearing: halfway, all tags visible. Range: board square to sensor.")
        input("Press Enter when ready...")
        with lock:
            samples.clear()
        if april_reader is not None:
            while not april_reader.queue.empty():
                april_reader.queue.get_nowait()
        deadline = time.monotonic() + 90
        while True:
            if april_reader is not None:
                while not april_reader.queue.empty():
                    _t, angles = april_reader.queue.get_nowait()
                    if len(angles) == 3:
                        with lock:
                            samples.append({str(k): v for k, v in angles.items()})
                if april_reader.error:
                    raise RuntimeError(f"AprilTag reader failed: {april_reader.error}")
            with lock:
                count = len(samples)
            if count >= target:
                break
            if time.monotonic() > deadline:
                raise RuntimeError(f"Only {count}/{target} valid samples in 90 seconds")
            time.sleep(.2)
        with lock:
            selected = samples[:target]
        output.parent.mkdir(parents=True, exist_ok=True)
        if args.mode == "bearing":
            output.write_text(json.dumps(selected, indent=2), encoding="utf-8")
        else:
            exists = output.exists() and output.stat().st_size > 0
            with output.open("a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not exists:
                    writer.writerow(("tape_m", "reading_m"))
                writer.writerows((args.tape_m, v) for v in selected)
        print("Saved", len(selected), "samples to", output)
    finally:
        try:
            if args.mode == "bearing":
                if april_reader is not None:
                    april_reader.stop()
                else:
                    bot.vision.unsub_detect_info(name="marker")
                bot.camera.stop_video_stream()
            else:
                bot.sensor.unsub_distance()
        finally:
            bot.close()


if __name__ == "__main__":
    main()
