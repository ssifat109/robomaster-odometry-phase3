"""Guide three separate straight-drive calibration runs and save tape vs odometry."""
import argparse
import csv
import threading
import time
from datetime import datetime
from pathlib import Path
from robot_connection import connect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-m", type=float, required=True, help="Approximately D/2, in metres")
    ap.add_argument("--speed-m-s", type=float, default=.08)
    ap.add_argument("--conn-type", choices=("ap", "sta"), default="ap")
    ap.add_argument("--output", default="data/calibration/travel.csv")
    ap.add_argument("--video", action="store_true", help="Record timestamped robot camera for this drive")
    args = ap.parse_args()
    if not .6 <= args.target_m <= 1.3:
        ap.error("Use a target approximately half of the required D (0.8-1.3 m typical)")
    if not 0 < args.speed_m_s <= .15:
        ap.error("Speed must be >0 and <=0.15 m/s")
    output = Path(args.output)
    existing = []
    if output.exists():
        with output.open(newline="", encoding="utf-8") as f:
            existing = list(csv.DictReader(f))
    if len(existing) >= 3:
        raise SystemExit(f"Three calibration drives already recorded in {output}")
    lock = threading.Lock()
    latest = {"x": None, "time": 0.0}

    def on_position(values):
        with lock:
            latest["x"] = float(values[0])
            latest["time"] = time.monotonic()

    bot = connect(args.conn_type)
    video_writer = None
    april_reader = None
    try:
        bot.chassis.sub_position(cs=0, freq=20, callback=on_position)
        if args.video:
            import cv2
            from apriltag_camera import AprilTagCamera
            video_path = output.parent / f"travel_run_{len(existing) + 1}.mp4"
            if video_path.exists():
                raise FileExistsError(video_path)
            bot.camera.start_video_stream(display=False, resolution="720p")
            video_writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 15, (1280, 720))
            if not video_writer.isOpened():
                raise RuntimeError(f"Could not create {video_path}")
            april_reader = AprilTagCamera(bot.camera, video_writer=video_writer)
            april_reader.start()
            print(f"Camera recording: {video_path}", flush=True)
        for run in range(len(existing) + 1, 4):
            input(f"Calibration drive {run}/3: return robot to marked start, clear lane, then press Enter...")
            with lock:
                origin = latest["x"]
                age = time.monotonic() - latest["time"]
            if origin is None or age > 1:
                raise RuntimeError("No fresh odometry; robot did not drive")
            started = time.monotonic()
            print(f"{datetime.now().isoformat(timespec='milliseconds')} | CALIBRATION DRIVE {run} START", flush=True)
            last_progress = started
            try:
                while True:
                    with lock:
                        x = latest["x"]
                        age = time.monotonic() - latest["time"]
                    if age > 1:
                        raise RuntimeError("Odometry stale; stopped")
                    if x - origin >= args.target_m:
                        break
                    if time.monotonic() - last_progress >= 1:
                        print(f"MOVE_FORWARD | odometry={x - origin:.3f} m / target={args.target_m:.3f} m", flush=True)
                        last_progress = time.monotonic()
                    if time.monotonic() - started > max(30, 3*args.target_m/args.speed_m_s):
                        raise RuntimeError("Drive timeout; stopped")
                    bot.chassis.drive_speed(x=args.speed_m_s, y=0, z=0, timeout=.5)
                    time.sleep(.1)
            finally:
                bot.chassis.drive_speed(x=0, y=0, z=0)
            time.sleep(.7)
            with lock:
                odometry = latest["x"] - origin
            print(f"Odometry travel: {odometry:.4f} m")
            print(f"{datetime.now().isoformat(timespec='milliseconds')} | CALIBRATION DRIVE {run} STOP", flush=True)
            tape = float(input("Independently tape the actual displacement (metres), then enter it: "))
            if tape <= 0:
                raise ValueError("Tape displacement must be positive")
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if output.stat().st_size == 0:
                    writer.writerow(("tape_m", "odometry_m"))
                writer.writerow((tape, odometry))
            print(f"Run {run} recorded: tape={tape:.4f}, odometry={odometry:.4f}")
        print("Saved", output)
    finally:
        try:
            bot.chassis.drive_speed(x=0, y=0, z=0)
            if april_reader is not None:
                april_reader.stop()
            if video_writer is not None:
                video_writer.release()
                bot.camera.stop_video_stream()
            bot.chassis.unsub_position()
        finally:
            bot.close()


if __name__ == "__main__":
    main()
