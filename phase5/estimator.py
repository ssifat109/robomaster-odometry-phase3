"""Phase 5 scalar Kalman estimator. Units: metres and radians."""
from __future__ import annotations

import math
import numpy as np


def wrap(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def relative_bearings(frame: dict[int, float]) -> dict[int, float]:
    if not {1, 2, 3}.issubset(frame):
        raise ValueError("A frame must contain tags 1, 2, and 3")
    return {tag: wrap(frame[tag] - frame[1]) for tag in (2, 3)}


def update_one(x: np.ndarray, P: np.ndarray, z: float, tag: int,
               viewpoint: str, sigma_rel: float) -> tuple[np.ndarray, np.ndarray, dict]:
    """K11-K24: one scalar relative-bearing correction, including 95% gate."""
    if tag not in (2, 3) or viewpoint not in ("start", "halfway"):
        raise ValueError("Invalid tag or viewpoint")
    if sigma_rel <= 0:
        raise ValueError("sigma_rel must be positive")
    x = np.asarray(x, dtype=float).copy()
    P = np.asarray(P, dtype=float).copy()
    a = x[0] - (x[1] if viewpoint == "halfway" else 0.0)
    yi = x[tag]
    if a <= 0:
        raise ValueError("Robot has reached or passed the tag line")
    q = a * a + yi * yi
    h = math.atan2(yi, a)
    e = wrap(z - h)
    H = np.zeros(4)
    H[0] = -yi / q
    H[1] = yi / q if viewpoint == "halfway" else 0.0
    H[tag] = a / q
    g = P @ H
    S = float(H @ g + sigma_rel**2)
    d2 = e * e / S
    accepted = d2 <= 3.84
    if accepted:
        x += g * (e / S)
        P -= np.outer(g, g) / S
        P = (P + P.T) / 2  # remove floating-point asymmetry only
    return x, P, {"tag": tag, "viewpoint": viewpoint, "z": z, "h": h,
                  "innovation": e, "d2": d2, "accepted": accepted,
                  "sigma": np.sqrt(np.maximum(np.diag(P), 0)).tolist()}


def estimate(trial: dict, noise: dict) -> dict:
    """Initialize from range and odometry once, then process recorded frames."""
    D_r = float(trial["range_m"]) + float(trial["sensor_ahead_camera_m"]) - float(noise.get("range_bias_m", 0))
    s_o = float(trial["travel_m"])
    if not D_r > s_o > 0:
        raise ValueError("Require range > travel > 0")
    sigma_r, sigma_s = float(noise["sigma_range_m"]), float(noise["sigma_travel_m"])
    sigma_rel = max(float(noise["sigma_relative_bearing_rad"]), math.sqrt(2) / float(trial.get("alpha_px", 905)))
    observations = []
    for viewpoint in ("start", "halfway"):
        for frame in trial[viewpoint + "_frames"]:
            angles = {int(k): float(v) for k, v in frame.items()}
            z = relative_bearings(angles)
            observations.extend((viewpoint, tag, z[tag]) for tag in (2, 3))
    if not observations or not trial["halfway_frames"] or not trial["start_frames"]:
        raise ValueError("Both viewpoints need complete frames")
    first_half = {int(k): float(v) for k, v in trial["halfway_frames"][0].items()}
    first_z = relative_bearings(first_half)
    x = np.array([D_r, s_o, (D_r - s_o) * math.tan(first_z[2]),
                  (D_r - s_o) * math.tan(first_z[3])], dtype=float)
    P = np.diag([sigma_r**2, sigma_s**2, .3**2, .3**2])
    initial = x.tolist()
    history = []
    for viewpoint, tag, z in observations:
        x, P, entry = update_one(x, P, z, tag, viewpoint, sigma_rel)
        history.append(entry)
    distances = {}
    for key, a, b in (("12", 2, None), ("13", 3, None), ("23", 2, 3)):
        value = abs(x[a] if b is None else x[a] - x[b])
        variance = P[a, a] if b is None else P[a, a] + P[b, b] - 2 * P[a, b]
        distances[key] = {"estimate_m": float(value), "sigma_m": math.sqrt(max(0, variance))}
    accepted = [h["d2"] for h in history if h["accepted"]]
    return {"initial_state": initial, "state": x.tolist(), "covariance": P.tolist(),
            "state_sigma": np.sqrt(np.maximum(np.diag(P), 0)).tolist(),
            "positions": {str(i): [float(x[0]), float(x[i]) if i != 1 else 0.0] for i in (1, 2, 3)},
            "distances": distances, "accepted": len(accepted),
            "rejected": len(history) - len(accepted),
            "mean_accepted_d2": float(np.mean(accepted)) if accepted else None,
            "sigma_relative_bearing_rad_used": sigma_rel, "history": history}
