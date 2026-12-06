"""Stationary Phase 5 hardware check. It never commands motion."""
import argparse
import threading
import time
from robot_connection import connect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conn-type", choices=("ap", "sta"), default="ap")
    ap.add_argument("--detector", choices=("apriltag", "dji"), default="apriltag")
    ap.add_argument("--tof-index", type=int, choices=range(4), default=0,
                    help="Which of the four SDK ToF channels faces the board")
    ap.add_argument("--no-range-sensor", action="store_true",
                    help="Check camera and odometry only; does not satisfy the sensor requirement")
    args = ap.parse_args()
    lock = threading.Lock()
    state = {"ids": set(), "complete_frames": 0, "tof_all_mm": None, "odom": None}
    april_reader = None

    def markers(items):
        with lock:
            ids = {str(item[4]) for item in items}
            state["ids"].update(ids)
            if {"1", "2", "3"}.issubset(ids):
                state["complete_frames"] += 1

    def distance(values):
        if values:
            with lock:
                state["tof_all_mm"] = tuple(values)

    def position(values):
        with lock:
            state["odom"] = tuple(values)

    bot = connect(args.conn_type)
    try:
        bot.camera.start_video_stream(display=False, resolution="720p")
        if args.detector == "dji":
            bot.vision.sub_detect_info(name="marker", color="red", callback=markers)
        else:
            from apriltag_camera import AprilTagCamera
            april_reader = AprilTagCamera(bot.camera)
            april_reader.start()
        if not args.no_range_sensor:
            bot.sensor.sub_distance(freq=10, callback=distance)
        bot.chassis.sub_position(cs=0, freq=10, callback=position)
        time.sleep(8)
        if april_reader is not None:
            while not april_reader.queue.empty():
                _t, angles = april_reader.queue.get_nowait()
                with lock:
                    state["ids"].update(str(k) for k in angles)
                    if {1, 2, 3}.issubset(angles):
                        state["complete_frames"] += 1
            if april_reader.error:
                raise RuntimeError(f"AprilTag reader failed: {april_reader.error}")
        with lock:
            print("Marker IDs seen:", sorted(state["ids"]))
            print("Frames containing all three:", state["complete_frames"])
            print("Latest ToF channels (mm):", state["tof_all_mm"])
            selected = state["tof_all_mm"][args.tof_index] if state["tof_all_mm"] is not None else None
            print(f"Selected ToF channel {args.tof_index} (mm):", selected)
            print("Latest chassis odometry:", state["odom"])
            good = state["complete_frames"] >= 5 and (args.no_range_sensor or (selected is not None and 100 <= selected <= 10000)) and state["odom"] is not None
        if not good:
            raise SystemExit("Preflight incomplete: check AprilTag IDs, ToF, and odometry before driving")
        print("PASS: camera and odometry available while stationary" + ("; range sensor absent" if args.no_range_sensor else "; range sensor available"))
    finally:
        try:
            if april_reader is not None:
                april_reader.stop()
            else:
                bot.vision.unsub_detect_info(name="marker")
            if not args.no_range_sensor:
                bot.sensor.unsub_distance()
            bot.chassis.unsub_position()
            bot.camera.stop_video_stream()
        finally:
            bot.close()


if __name__ == "__main__":
    main()
