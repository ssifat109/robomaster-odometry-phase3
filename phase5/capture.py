"""Collect one Phase 5 trial from an EP Core with printed AprilTags or DJI markers."""
import argparse
import json
import math
import threading
import time
from datetime import datetime
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    ap.add_argument("--sensor-ahead-camera-m", type=float, required=True)
    ap.add_argument("--manual-range-m", type=float,
                    help="Tape-measured camera-to-tag-line distance; fallback when no non-camera sensor exists")
    ap.add_argument("--range-bias-m", type=float, help="Override calibrated bias; otherwise read data/noise.json")
    ap.add_argument("--alpha-px", type=float, help="Overrides measured camera focal value")
    ap.add_argument("--speed-m-s", type=float, default=.08)
    ap.add_argument("--burst-s", type=float, default=8)
    ap.add_argument("--video", action="store_true", help="Record robot camera MP4 alongside trial JSON")
    ap.add_argument("--conn-type", default="ap", choices=("ap", "sta"))
    ap.add_argument("--detector", choices=("apriltag", "dji"), default="apriltag")
    ap.add_argument("--tof-index", type=int, choices=range(4), default=0,
                    help="SDK ToF channel facing the tag board, shown by preflight")
    args = ap.parse_args()
    from camera_calibration import resolve_alpha
    args.alpha_px = resolve_alpha(args.alpha_px)
    if Path(args.output).exists():
        raise SystemExit(f"Refusing to overwrite existing trial: {args.output}")
    if args.video and Path(args.output).with_suffix(".mp4").exists():
        raise SystemExit(f"Refusing to overwrite existing video: {Path(args.output).with_suffix('.mp4')}")
    if args.manual_range_m is not None:
        if args.sensor_ahead_camera_m != 0:
            raise SystemExit("Manual camera-to-line distance requires --sensor-ahead-camera-m 0")
        if args.range_bias_m not in (None, 0):
            raise SystemExit("Manual range cannot have a ToF bias correction")
        args.range_bias_m = 0.0
    elif args.range_bias_m is None:
        noise_path = Path("data/noise.json")
        if not noise_path.exists():
            raise SystemExit("Calibrate first, or pass --range-bias-m 0 to use an explicit zero correction")
        args.range_bias_m = float(json.loads(noise_path.read_text(encoding="utf-8"))["range_bias_m"])
    from robot_connection import connect

    lock = threading.Lock()
    latest = {"markers": {}, "distance_mm": None, "x": None, "position_time": 0}
    frames = []
    ranges = []
    positions = []
    running = True
    video_stop = threading.Event()
    video_thread = None
    video_writer = None
    april_reader = None

    def on_markers(items):
        nonlocal running
        t = time.monotonic()
        seen = {}
        for u, _v, _w, _h, marker in items:
            try:
                tag = int(marker)
            except (ValueError, TypeError):
                continue
            if tag in (1, 2, 3):
                if not 0 <= u <= 1:
                    raise ValueError("SDK marker horizontal coordinate is not normalized")
                seen[tag] = math.atan((.5 - u) * 1280 / args.alpha_px)
        with lock:
            latest["markers"] = seen
            if running and len(seen) == 3:
                frames.append((t, {str(k): v for k, v in seen.items()}))

    def on_distance(values):
        if values:
            measured_mm = float(values[args.tof_index])
            with lock:
                latest["distance_mm"] = measured_mm
                if running and 100 <= measured_mm <= 10000:
                    ranges.append((time.monotonic(), measured_mm / 1000))

    def on_position(values):
        with lock:
            latest["x"] = float(values[0])
            latest["position_time"] = time.monotonic()
            if running:
                positions.append((latest["position_time"], float(values[0])))

    bot = connect(args.conn_type)
    try:
        if args.detector == "dji":
            bot.vision.sub_detect_info(name="marker", color="red", callback=on_markers)
        if args.manual_range_m is None:
            bot.sensor.sub_distance(freq=10, callback=on_distance)
        bot.chassis.sub_position(cs=0, freq=20, callback=on_position)
        # Video fixes the detector stream at 720p and gives evidence for the trial.
        bot.camera.start_video_stream(display=False, resolution="720p")
        if args.video:
            import cv2
            video_path = Path(args.output).with_suffix(".mp4")
            video_path.parent.mkdir(parents=True, exist_ok=True)
            video_writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 15, (1280, 720))
            if not video_writer.isOpened():
                raise RuntimeError(f"Could not create {video_path}")
        if args.detector == "apriltag":
            from apriltag_camera import AprilTagCamera
            april_reader = AprilTagCamera(bot.camera, args.alpha_px, video_writer)
            april_reader.start()
        elif args.video:
            def record_video():
                while not video_stop.is_set():
                    try:
                        frame = bot.camera.read_cv2_image(timeout=1, strategy="newest")
                        if frame is not None:
                            video_writer.write(frame)
                    except Exception as exc:
                        print("Video recording stopped:", exc)
                        break
            video_thread = threading.Thread(target=record_video, daemon=True)
            video_thread.start()
        print(f"{datetime.now().isoformat(timespec='milliseconds')} | Robot ready. Camera fixed ahead; tags 1/2/3 must be visible at both stops.", flush=True)
        input("Place robot at start, clear path, then press Enter to capture start burst...")
        t0 = time.monotonic()
        time.sleep(args.burst_s)
        if april_reader is not None:
            while not april_reader.queue.empty():
                t, angles = april_reader.queue.get_nowait()
                if len(angles) == 3:
                    frames.append((t, {str(k): v for k, v in angles.items()}))
            if april_reader.error:
                raise RuntimeError(f"AprilTag camera reader failed: {april_reader.error}")
        start = [f for t, f in frames if t >= t0]
        start_ranges = [r for t, r in ranges if t >= t0 and t <= t0 + args.burst_s]
        if len(start) < 5 or (args.manual_range_m is None and not start_ranges):
            raise RuntimeError("Insufficient start marker frames or valid ToF readings")
        range_m = args.manual_range_m if args.manual_range_m is not None else sorted(start_ranges)[len(start_ranges)//2]
        corrected = range_m + args.sensor_ahead_camera_m - args.range_bias_m
        if not 1.6 <= corrected <= 2.6:
            raise RuntimeError(f"Corrected D={corrected:.3f} m outside required 1.6-2.6 m")
        target = corrected / 2
        print(f"{'Manual tape' if args.manual_range_m is not None else 'ToF median'} {range_m:.3f} m; corrected D {corrected:.3f} m; drive target {target:.3f} m")
        print(f"{datetime.now().isoformat(timespec='milliseconds')} | START BURST COMPLETE | trial drive will begin after the next Enter", flush=True)
        input("Confirm board is square and travel lane is clear; press Enter to drive...")
        with lock:
            origin = latest["x"]
        if origin is None:
            raise RuntimeError("No odometry")
        print(f"{datetime.now().isoformat(timespec='milliseconds')} | DRIVE START", flush=True)
        started = time.monotonic()
        travel = 0.0
        last_progress = -1.0
        try:
            while True:
                with lock:
                    x = latest["x"]
                    age = time.monotonic() - latest["position_time"]
                if age > 1:
                    raise RuntimeError("Odometry stale; stopped")
                travel = x - origin
                if time.monotonic() - last_progress >= 1.0:
                    print(f"MOVE_FORWARD | odometry={travel:.3f} m / target={target:.3f} m", flush=True)
                    last_progress = time.monotonic()
                if travel >= target:
                    break
                if time.monotonic() - started > max(30, 3 * target / args.speed_m_s):
                    raise RuntimeError("Drive timeout; stopped")
                bot.chassis.drive_speed(x=args.speed_m_s, y=0, z=0, timeout=.5)
                time.sleep(.1)
        finally:
            bot.chassis.drive_speed(x=0, y=0, z=0)
        time.sleep(.7)
        with lock:
            travel = latest["x"] - origin
        print(f"{datetime.now().isoformat(timespec='milliseconds')} | DRIVE STOP | odometry travel {travel:.3f} m", flush=True)
        print("HALFWAY BURST | camera collecting all three tags", flush=True)
        t1 = time.monotonic()
        time.sleep(args.burst_s)
        if april_reader is not None:
            while not april_reader.queue.empty():
                t, angles = april_reader.queue.get_nowait()
                if len(angles) == 3:
                    frames.append((t, {str(k): v for k, v in angles.items()}))
            if april_reader.error:
                raise RuntimeError(f"AprilTag camera reader failed: {april_reader.error}")
        halfway = [f for t, f in frames if t >= t1]
        if len(halfway) < 5:
            raise RuntimeError("Insufficient halfway frames")
        result = {"captured_at": datetime.now().isoformat(), "range_m": range_m,
                  "sensor_ahead_camera_m": args.sensor_ahead_camera_m,
                  "travel_m": travel, "alpha_px": args.alpha_px, "detector": args.detector,
                  "tof_index": args.tof_index,
                  "range_source": "manual_tape_fallback" if args.manual_range_m is not None else "tof_sensor",
                  "start_frames": start, "halfway_frames": halfway,
                  "start_ranges_m": start_ranges,
                  "notes": "Raw marker angles in radians; +y left. Range source in range_source."}
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print("Saved", output)
    finally:
        running = False
        video_stop.set()
        if april_reader is not None:
            april_reader.stop()
        try:
            bot.chassis.drive_speed(x=0, y=0, z=0)
            if video_thread is not None:
                video_thread.join(timeout=2)
            if video_writer is not None:
                video_writer.release()
            bot.camera.stop_video_stream()
            if args.detector == "dji":
                bot.vision.unsub_detect_info(name="marker")
            if args.manual_range_m is None:
                bot.sensor.unsub_distance()
            bot.chassis.unsub_position()
        finally:
            bot.close()


if __name__ == "__main__":
    main()
