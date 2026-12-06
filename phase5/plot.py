"""Plot estimated tag positions and their 95% D-y covariance ellipses."""
import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("estimate")
    ap.add_argument("--output")
    args = ap.parse_args()
    data = json.loads(Path(args.estimate).read_text(encoding="utf-8"))
    x, P = np.array(data["state"]), np.array(data["covariance"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot([0, x[0]], [0, 0], "k--", alpha=.5)
    ax.scatter([0], [0], marker="s", c="black", label="Start camera")
    ax.scatter([x[1]], [0], marker="^", c="gray", label="Halfway camera")
    for tag, color in ((1, "tab:blue"), (2, "tab:orange"), (3, "tab:green")):
        y = 0 if tag == 1 else x[tag]
        block = P[np.ix_([0, tag], [0, tag])] if tag != 1 else np.array([[P[0,0],0],[0,0]])
        vals, vecs = np.linalg.eigh(block)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        angle = np.degrees(np.arctan2(vecs[1, 0], vecs[0, 0]))
        ellipse = Ellipse((x[0], y), 2*2.448*np.sqrt(max(vals[0],0)),
                          2*2.448*np.sqrt(max(vals[1],0)), angle=angle,
                          facecolor="none", edgecolor=color, lw=1.5)
        ax.add_patch(ellipse)
        ax.scatter([x[0]], [y], c=color, label=f"Tag {tag}")
    ax.set(xlabel="x forward (m)", ylabel="y left (m)", title="Estimated three-tag map with 95% ellipses")
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(alpha=.3)
    ax.legend()
    fig.tight_layout()
    output = Path(args.output) if args.output else Path(args.estimate).with_suffix(".png")
    fig.savefig(output, dpi=180)
    print(output)


if __name__ == "__main__":
    main()
