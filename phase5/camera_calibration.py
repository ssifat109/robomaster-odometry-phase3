"""Use the measured 720p focal value when available, otherwise course default."""
import json
from pathlib import Path


def resolve_alpha(value=None):
    if value is not None:
        return float(value)
    path = Path("data/calibration/camera_focal_check.json")
    if path.exists():
        return float(json.loads(path.read_text(encoding="utf-8"))["alpha_median_px"])
    return 905.0
