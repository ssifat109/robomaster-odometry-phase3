"""Assemble the Phase 5 title card and five three-view trial collages."""
import argparse
from pathlib import Path
import subprocess
import sys

# Keep the bundled video renderer usable even if the original course venv is absent.
VENDOR = Path(__file__).resolve().parent / "vendor"
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))

import imageio_ffmpeg

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parent
SOURCE = ROOT / "vedio"
OUTPUT = SOURCE / "final_phase5_video.mp4"
MAIN_CARD = PHASE / "results" / "video" / "phase5_thumbnail_combined.png"
TRIAL_CARDS = PHASE / "results" / "video"
TRIAL_MAPS = PHASE / "results"


def run(cmd):
    subprocess.run(cmd, check=True)


def video_duration(ffmpeg, path):
    import re
    result = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
    if not match:
        raise RuntimeError(f"Could not read duration for {path}")
    return int(match.group(1))*3600 + int(match.group(2))*60 + float(match.group(3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial-only", type=int, choices=range(1, 6), help="Build one trial collage preview")
    ap.add_argument("--output", type=Path, help="Output MP4 path")
    args = ap.parse_args()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    target = args.output or SOURCE / (f"trial_{args.trial_only}_collage_preview.mp4" if args.trial_only else OUTPUT.name)
    if target.exists():
        raise SystemExit(f"Refusing to overwrite existing output: {target}")
    SOURCE.mkdir(parents=True, exist_ok=True)
    work = SOURCE / "_assembly_work"
    work.mkdir(exist_ok=True)
    segments = []

    def card_path(trial):
        return TRIAL_CARDS / f"trial_{trial:02d}_thumbnail.png"

    def map_path(trial):
        return TRIAL_MAPS / f"trial_{trial}_estimate.png"

    def trial_paths(trial):
        return [SOURCE / f"trial_{trial}.mp4", SOURCE / f"trial_{trial}_screen.mp4", SOURCE / f"{trial}.mp4"]

    trials = [args.trial_only] if args.trial_only else [5, 4, 3, 2, 1]
    required = [card_path(t) for t in trials] + [map_path(t) for t in trials] + [p for t in trials for p in trial_paths(t)]
    if not args.trial_only:
        required.append(MAIN_CARD)
    missing = [p for p in required if not p.is_file() or p.stat().st_size == 0]
    if missing:
        raise SystemExit("Missing or empty inputs:\n" + "\n".join(str(p) for p in missing))

    def make_card(image, filename):
        out = work / filename
        run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "2", "-i", str(image),
             "-f", "lavfi", "-t", "2", "-i", "anullsrc=r=48000:cl=stereo",
             "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p",
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
             "-c:a", "aac", "-ar", "48000", "-ac", "2", "-t", "2", "-movflags", "+faststart", str(out)])
        segments.append(out)

    def make_collage(trial):
        paths = trial_paths(trial)
        durations = [video_duration(ffmpeg, p) for p in paths]
        out = work / f"trial_{trial}_collage.mp4"
        filters = ["color=c=black:s=1920x1080:r=30:d=9[canvas]"]
        # Layout: phone large on the left; command panel top-right; robot view bottom-right.
        for i, dur in enumerate(durations):
            filters.append(f"[{i}:v]setpts=(PTS-STARTPTS)*9/{dur:.9f},fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=9,scale=936:526:force_original_aspect_ratio=decrease,pad=936:526:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1[v{i}]")
        filters.append("[canvas][v2]overlay=16:277:shortest=1[c1]")
        filters.append("[c1][v1]overlay=968:8:shortest=1[c2]")
        filters.append("[c2][v0]overlay=968:546:shortest=1,setsar=1[vout]")
        filters.append(f"[2:a]asetpts=PTS-STARTPTS,atempo={durations[2]/9.0:.9f},apad=pad_dur=9,atrim=duration=9,asetpts=PTS-STARTPTS[aout]")
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-y"]
        for p in paths:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", ";".join(filters), "-map", "[vout]", "-map", "[aout]", "-t", "9",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "21", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out)]
        run(cmd)
        segments.append(out)

    if args.trial_only:
        make_collage(args.trial_only)
    else:
        make_card(MAIN_CARD, "00_main_thumbnail.mp4")
        for t in trials:
            make_card(card_path(t), f"{6-t:02d}_trial_{t:02d}_thumbnail.mp4")
            make_collage(t)
            make_card(map_path(t), f"{6-t:02d}_trial_{t:02d}_map.mp4")
        segments = [work / "00_main_thumbnail.mp4"] + [s for t in trials for s in (
            work / f"{6-t:02d}_trial_{t:02d}_thumbnail.mp4",
            work / f"trial_{t}_collage.mp4",
            work / f"{6-t:02d}_trial_{t:02d}_map.mp4",
        )]

    listfile = work / "concat.txt"
    listfile.write_text("\n".join("file '" + str(p).replace("'", "'\\''") + "'" for p in segments) + "\n", encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg, "-hide_banner", "-loglevel", "warning", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
         "-c", "copy", "-movflags", "+faststart", str(target)])
    print(f"Saved {target}")
    print(f"Expected duration: {9 if args.trial_only else 67} seconds")


if __name__ == "__main__":
    main()
