"""Put synchronized robot, command-panel, and phone recordings side by side."""
import argparse
from pathlib import Path
import subprocess

import imageio_ffmpeg


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--robot", default="data/trials/trial_1.mp4")
    p.add_argument("--screen", default="results/video/trial_1_screen.mp4")
    p.add_argument("--phone", required=True)
    p.add_argument("--output", default="results/video/trial_1_collage.mp4")
    p.add_argument("--robot-offset", type=float, default=0,
                   help="Seconds to trim from the beginning of the robot clip")
    p.add_argument("--screen-offset", type=float, default=0)
    p.add_argument("--phone-offset", type=float, default=0)
    args = p.parse_args()
    paths = [Path(args.robot), Path(args.screen), Path(args.phone)]
    for path in paths:
        if not path.is_file() or path.stat().st_size == 0:
            p.error(f"Missing or empty recording: {path}")
    output = Path(args.output)
    if output.exists():
        p.error(f"Refusing to overwrite: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "warning"]
    for offset, path in zip((args.robot_offset, args.screen_offset, args.phone_offset), paths):
        if offset < 0:
            p.error("Offsets must be nonnegative")
        if offset:
            cmd += ["-ss", str(offset)]
        cmd += ["-i", str(path)]
    panels = []
    for i in range(3):
        panels.append(f"[{i}:v]setpts=PTS-STARTPTS,fps=15,scale=640:480:force_original_aspect_ratio=decrease,pad=640:480:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1[v{i}]")
    panels.append("[v0][v1][v2]hstack=inputs=3:shortest=1[v]")
    cmd += ["-filter_complex", ";".join(panels), "-map", "[v]", "-map", "2:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(output)]
    print("Creating", output, flush=True)
    subprocess.run(cmd, check=True)
    print("Saved", output)


if __name__ == "__main__":
    main()
