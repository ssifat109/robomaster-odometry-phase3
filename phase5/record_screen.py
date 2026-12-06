"""Capture the dedicated command-panel window at 15 fps with bundled FFmpeg."""
import argparse
from pathlib import Path
import subprocess
import sys
import imageio_ffmpeg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output")
    ap.add_argument("--seconds", type=int, default=180)
    ap.add_argument("--title", default="RoboMaster Phase 5 Command Panel")
    args = ap.parse_args()
    output = Path(args.output)
    if output.exists():
        raise SystemExit(f"Refusing to overwrite {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-y", "-f", "gdigrab",
           "-framerate", "15", "-draw_mouse", "0", "-i", f"title={args.title}",
           "-t", str(args.seconds), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
           "-c:v", "libx264", "-preset", "ultrafast",
           "-crf", "23", "-pix_fmt", "yuv420p", str(output)]
    print("Screen recording:", output, flush=True)
    result = subprocess.run(cmd)
    if result.returncode or not output.exists() or output.stat().st_size == 0:
        raise SystemExit(result.returncode or 1)
    print("Saved", output, flush=True)


if __name__ == "__main__":
    main()
