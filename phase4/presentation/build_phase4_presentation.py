"""Build the Phase 4 oral presentation from the recorded project data."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation"
OUT.mkdir(exist_ok=True)
HERE = OUT

REPO = "https://github.com/ssifat109/robomaster-odometry-phase3/tree/main/phase4"
CODE = "https://github.com/ssifat109/robomaster-odometry-phase3/blob/main/phase4/scripts/"
VIDEO = "https://youtube.com/shorts/OIwx5EAHnV4"


def graphs():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    cfg = json.loads((ROOT / "config.json").read_text())
    rows = list(csv.DictReader((ROOT / "raw/trial_13.csv").open(newline="")))
    t0 = next(float(r["time_s"]) for r in rows if r["type"] == "drive_start")
    pre = [r for r in rows if r["type"] == "odom" and float(r["time_s"]) < t0]
    x0, y0 = float(pre[-1]["value_1"]), float(pre[-1]["value_2"])
    yaw = next(math.radians(float(r["value_1"])) for r in rows if r["type"] == "attitude")
    ts, xs = [], []
    for r in rows:
        if r["type"] != "odom":
            continue
        t = float(r["time_s"]) - t0
        if t < 0 or t > cfg["duration_s"] + 0.1:
            continue
        dx, dy = float(r["value_1"]) - x0, float(r["value_2"]) - y0
        ts.append(t)
        xs.append(math.cos(yaw) * dx + math.sin(yaw) * dy)
    ts, xs = np.array(ts), np.array(xs)
    # Derivative over a 0.6 s window smooths the SDK's sampled position signal.
    vel = np.empty_like(xs)
    for i, t in enumerate(ts):
        lo = np.searchsorted(ts, t - 0.3)
        hi = min(len(ts) - 1, np.searchsorted(ts, t + 0.3))
        vel[i] = (xs[hi] - xs[lo]) / max(ts[hi] - ts[lo], 1e-6)

    navy, cyan, orange = "#0B1832", "#00AEBB", "#E88938"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
    fig, ax = plt.subplots(2, 1, figsize=(11.4, 6.2), sharex=True, gridspec_kw={"hspace": .3})
    fig.patch.set_facecolor("white")
    ax[0].plot(ts, np.full_like(ts, .1), color=cyan, lw=2.8, label="Commanded reference")
    ax[0].plot(ts, vel, color=orange, lw=1.8, alpha=.85, label="Odometry-derived (0.6 s window)")
    ax[0].set_ylabel("Forward velocity (m/s)")
    ax[0].set_ylim(-.04, .25)
    ax[0].legend(loc="upper left", frameon=False, fontsize=10)
    ax[1].plot(ts, .1 * ts, color=cyan, lw=2.8, label="Integrated command: x = 0.10t")
    ax[1].plot(ts, xs, color=orange, lw=2.4, label="Odometry x, trial 13")
    ax[1].set_ylabel("Forward x (m)")
    ax[1].set_xlabel("Time after drive_start (s)")
    ax[1].legend(loc="upper left", frameon=False, fontsize=10)
    for a in ax:
        a.grid(color="#DCE4EA", lw=.8)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=navy)
    fig.savefig(OUT / "reference_velocity_x.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.7, 4.5))
    ax.plot([0, 1.35], [0, 0], color=cyan, linewidth=4, label="Commanded straight path")
    ax.scatter([0], [0], s=95, color=navy, label="Start")
    ax.scatter([1.17], [.4], marker="s", s=135, color=orange, label="Tag ID 3")
    ax.annotate("+x forward", xy=(.9, 0), xytext=(.55, -.11), color=navy,
                arrowprops={"arrowstyle": "->", "color": navy})
    ax.annotate("+y left", xy=(0, .3), xytext=(.1, .18), color=navy,
                arrowprops={"arrowstyle": "->", "color": navy})
    ax.set(xlim=(-.15, 1.55), ylim=(-.2, .62), xlabel="x (m)", ylabel="y (m)")
    ax.grid(color="#DCE4EA")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False, fontsize=10)
    fig.savefig(OUT / "planned_path.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def deck():
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.enum.shapes import MSO_SHAPE

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    NAVY = RGBColor(11, 24, 50)
    TEAL = RGBColor(0, 174, 187)
    ORANGE = RGBColor(232, 137, 56)
    WHITE = RGBColor(255, 255, 255)
    LIGHT = RGBColor(244, 248, 250)
    MUTED = RGBColor(72, 91, 111)
    FONT = "Aptos"

    def box(slide, x, y, w, h, fill=None, line=None, radius=False):
        s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
        s.fill.solid()
        s.fill.fore_color.rgb = fill or WHITE
        s.line.fill.background() if line is None else None
        if line is not None:
            s.line.color.rgb = line
        return s

    def txt(slide, x, y, w, h, value, size=20, color=NAVY, bold=False, align=None,
            font=FONT, margin=.02, valign=MSO_ANCHOR.TOP):
        s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = s.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(margin)
        tf.margin_top = tf.margin_bottom = Inches(margin)
        tf.vertical_anchor = valign
        for j, line in enumerate(value.split("\n")):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.text = line
            p.font.name = font
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = color
            p.space_after = Pt(6)
            if align is not None:
                p.alignment = align
        return s

    def base(title, number, subtitle=None):
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = WHITE
        box(s, 0, 0, 13.333, .12, TEAL)
        txt(s, .54, .34, 12.2, .55, title, 27, NAVY, True)
        if subtitle:
            txt(s, .56, .94, 12, .43, subtitle, 15, MUTED)
        box(s, .55, 7.03, 12.22, .012, RGBColor(218, 227, 232))
        txt(s, .57, 7.11, 7, .22, "SCE 672  •  Phase 4  •  Shakib Al Sifat", 9, MUTED)
        txt(s, 12.2, 7.1, .5, .25, str(number).zfill(2), 10, MUTED, align=PP_ALIGN.RIGHT)
        return s

    def say(s, text, y=6.03, h=.75):
        box(s, .56, y, 12.2, h, LIGHT)
        txt(s, .75, y+.10, 11.8, h-.18, "WHAT I WILL SAY  " + text, 13.4, NAVY)

    def link(s, x, y, w, label, url, size=12, color=TEAL):
        shape = txt(s, x, y, w, .38, label, size, color, True)
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                r.hyperlink.address = url
                r.font.color.rgb = color

    def img(s, path, x, y, w, h=None):
        if h is None:
            s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
        else:
            s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))

    def card(s, x, y, w, h, title, body, accent=TEAL):
        box(s, x, y, w, h, LIGHT)
        box(s, x, y, .08, h, accent)
        txt(s, x+.25, y+.16, w-.45, .35, title, 17, NAVY, True)
        txt(s, x+.25, y+.58, w-.45, h-.72, body, 15.3, NAVY)

    # 1 cover
    s = prs.slides.add_slide(blank)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
    box(s, 0, 0, .16, 7.5, TEAL)
    txt(s, .7, .65, 7.3, .55, "ADVANCED ROBOTICS  •  SCE 672", 19, TEAL, True)
    txt(s, .7, 1.45, 7.6, 1.5, "Phase 4\nBearing aided EKF localization", 33, WHITE, True)
    txt(s, .72, 3.55, 7.2, 1.15,
        "I compare chassis odometry with an Extended Kalman Filter that uses the camera bearing to one fixed AprilTag.",
        20, WHITE)
    txt(s, .72, 5.85, 6.7, .75, "Shakib Al Sifat\nStudent ID 202613880", 18, WHITE, True)
    # Use the previously approved stylized cover artwork as an illustration crop.
    img(s, ROOT / "output/phase4_cover_alternative_1_navy.png", 8.75, 1.05, 4.1, 5.35)
    txt(s, 8.9, 6.56, 3.8, .25, "Robot artwork is illustrative", 10, RGBColor(196, 214, 229))

    # 2 setup / experiment
    s = base("What I tested", 2, "Eight comparable runs: trials 06–13")
    img(s, OUT / "planned_path.png", .55, 1.55, 6.05, 3.8)
    card(s, 6.83, 1.53, 5.85, 3.89, "Fixed setup",
         "Start pose: (0, 0, 0°). +x is forward and +y is left. AprilTag 36h11 ID 3 is configured at (1.17, 0.40) m. The black marker square is 0.142 m. I measured the final chassis center with a tape for ground truth.")
    say(s, "I reset the robot to the same marked start before each run. The tag gives a bearing observation while the robot moves straight.")

    # 3 path & command
    s = base("Path and robot command in the GitHub code", 3, "This phase uses a fixed straight command, not an autonomous path planner")
    card(s, .57, 1.55, 5.9, 3.75, "Reference path",
         "config.json sets forward_speed_mps = 0.10 and duration_s = 13.5. Therefore the ideal command integral is xref(t) = 0.10t and yref(t) = 0 during motion. The expected command distance is 1.35 m.")
    box(s, 6.73, 1.55, 6.0, 3.75, NAVY)
    txt(s, 7.05, 1.86, 5.4, 2.75,
        "113  events.put(('drive_start', ...))\n115  while elapsed < duration:\n118      chassis.drive_speed(\n             x=cfg['forward_speed_mps'],\n             y=0, z=0, timeout=0.25)\n120  chassis.drive_speed(x=0, y=0, z=0)",
        17, WHITE, font="Consolas")
    link(s, 7.02, 4.86, 5.35, "Open run_trial.py lines 113–120 on GitHub", CODE+"run_trial.py#L113-L120", color=WHITE)
    say(s, "The 0.10 m/s command goes directly to the RoboMaster chassis SDK at line 118. The robot receives repeated speed commands, then a zero command stops it.")

    # 4 command vs actual x
    s = base("Commanded velocity and forward x", 4, "Trial 13 example; the orange curves come from recorded odometry")
    img(s, OUT / "reference_velocity_x.png", .85, 1.34, 11.64, 4.58)
    say(s, "The cyan lines are the 0.10 m/s command and its integral. Orange is the SDK odometry response. The reference is a command, not tape measured position.", y=6.11, h=.67)

    # 5 sensors/data
    s = base("What the robot measures and what my code records", 5)
    card(s, .57, 1.55, 3.82, 3.94, "Odometry + yaw",
         "The SDK callbacks record x and y position and chassis yaw at 10 Hz. Each event receives a monotonic timestamp. The replay converts odometry into forward, left and heading increments.")
    card(s, 4.76, 1.55, 3.82, 3.94, "Camera + tag",
         "The camera streams 720p frames. OpenCV detects AprilTag ID 3, records the image x center, and converts that pixel coordinate into a horizontal bearing angle.", ORANGE)
    card(s, 8.95, 1.55, 3.82, 3.94, "Offline analysis",
         "After the run, analyze.py replays timestamped events. Odometry and EKF estimates come from the same saved observations. The EKF does not steer the robot during the experiment.")
    link(s, .64, 5.60, 6.0, "Capture code: run_trial.py lines 45–80, 94–99", CODE+"run_trial.py#L45-L99")
    link(s, 6.70, 5.60, 5.9, "Replay code: analyze.py lines 20–87", CODE+"analyze.py#L20-L87")
    say(s, "This distinction matters: the robot follows the speed command. I estimate its position afterward using the saved wheel odometry and camera detections.", y=6.16, h=.62)

    # 6 motion model
    s = base("EKF prediction: how odometry moves the estimated pose", 6)
    box(s, .57, 1.55, 5.82, 3.83, NAVY)
    txt(s, .84, 1.81, 5.27, 2.88,
        "State:  s = [x, y, θ]ᵀ\n\nx⁻ = x + cosθ·Δf − sinθ·Δl\ny⁻ = y + sinθ·Δf + cosθ·Δl\nθ⁻ = wrap(θ + Δθ)\n\nP⁻ = F P Fᵀ + Q", 21, WHITE)
    card(s, 6.7, 1.55, 6.05, 3.83, "What these terms mean",
         "Δf and Δl are body-frame forward and left odometry increments. Δθ comes from relative chassis yaw. F is the motion Jacobian, P is the pose covariance, and Q adds assumed motion uncertainty at every odometry step.")
    link(s, .67, 5.49, 6.0, "Equation implementation: ekf.py lines 41–51", CODE+"ekf.py#L41-L51")
    link(s, 6.83, 5.49, 5.6, "Odometry conversion: analyze.py lines 40–69", CODE+"analyze.py#L40-L69")
    say(s, "Every odometry callback calls predict(). The filter rotates the robot-frame displacement by its estimated heading, then propagates uncertainty with the Jacobian.", y=6.12, h=.67)

    # 7 observation model
    s = base("Camera measurement: one angle to the fixed tag", 7)
    box(s, .57, 1.55, 6.08, 3.75, NAVY)
    txt(s, .87, 1.82, 5.55, 2.87,
        "Pixel bearing:\nβobs = −atan((u − cu) / fx)\n\nExpected bearing:\nβpred = wrap[atan2(yT − yC, xT − xC)\n                  − θ − camera yaw]", 18.5, WHITE)
    card(s, 6.93, 1.55, 5.84, 3.75, "Geometry in the code",
         "u is the detected tag center in pixels and cu is the calibrated image center. (xC, yC) is the camera's floor position, including its chassis offset. (xT, yT) is the known tag position. H is the bearing Jacobian.", ORANGE)
    link(s, .68, 5.43, 5.95, "Camera bearing: ekf.py lines 67–77", CODE+"ekf.py#L67-L77")
    link(s, 6.89, 5.43, 5.88, "Tag model + H: ekf.py lines 10–29", CODE+"ekf.py#L10-L29")
    say(s, "The tag does not measure the robot's full x and y directly. It gives one horizontal angle, which I compare with the angle predicted from the current state.", y=6.10, h=.69)

    # 8 correction
    s = base("EKF correction: where the formula enters the code", 8)
    box(s, .57, 1.55, 6.08, 3.96, NAVY)
    txt(s, .85, 1.82, 5.55, 3.28,
        "Innovation: r = wrap(βobs − βpred)\nS = H P⁻ Hᵀ + R\nK = P⁻ Hᵀ / S\ns⁺ = s⁻ + K r\nP⁺ = (I − KH)P⁻(I − KH)ᵀ + KRKᵀ", 20, WHITE)
    card(s, 6.93, 1.55, 5.84, 3.96, "How I explain it",
         "The innovation is the observed minus predicted tag angle. K decides how much the estimate moves. I used 3° bearing standard deviation (R) and per-step motion standard deviations of 7 mm, 7 mm and 0.5° (Q). The Joseph covariance form helps preserve numerical stability.")
    link(s, .67, 5.61, 6.2, "Correction code: ekf.py lines 53–65", CODE+"ekf.py#L53-L65")
    link(s, 6.89, 5.61, 5.8, "Tag updates: analyze.py lines 73–87", CODE+"analyze.py#L73-L87")
    say(s, "I use these equations only during offline replay. Each accepted tag observation corrects the pose estimate and covariance.", y=6.14, h=.64)

    # 9 trajectories
    s = base("Odometry and EKF trajectories across the eight runs", 9)
    img(s, ROOT / "results/trajectories.png", .63, 1.38, 8.2, 4.9)
    card(s, 9.05, 1.54, 3.68, 3.9, "How to read this",
         "Dashed curves show odometry. Solid curves show the EKF. Red square is the tag. Black crosses are tape-measured endpoints. The EKF curves generally shift left of the measured endpoints.")
    say(s, "All eight runs started from the same marked pose. This graph shows the estimated paths, while the black crosses provide independent final-position checks.", y=6.21, h=.59)

    # 10 error comparison
    s = base("Tracking error: measured endpoint versus estimates", 10, "There is no full ground-truth trajectory, so I report endpoint errors")
    img(s, ROOT / "results/report_figures/position_errors.png", .52, 1.38, 7.75, 4.35)
    card(s, 8.54, 1.55, 4.2, 3.92, "Eight-trial summary",
         "Mean Euclidean endpoint error:\nOdometry  3.30 cm\nEKF             6.00 cm\n\nError = √[(x̂−xm)² + (ŷ−ym)²]\nThe EKF mean signed y residual is +5.19 cm, a leftward bias.", ORANGE)
    say(s, "I calculated each error against my tape-measured final chassis center. In this data, the camera update made the endpoint estimate worse, so I do not claim an accuracy improvement.", y=6.13, h=.65)

    # 11 findings
    s = base("What the result means and what I would improve", 11)
    card(s, .57, 1.55, 3.82, 3.85, "What worked",
         "The robot completed repeated straight runs. AprilTag ID 3 remained detectable. The code recorded timestamped odometry, yaw and image observations. The filter generated estimates and uncertainty.")
    card(s, 4.76, 1.55, 3.82, 3.85, "What the data says",
         "The EKF had a consistent leftward endpoint bias. More camera updates did not remove it. A systematic geometry or calibration error is plausible, but the eight trials do not isolate a single cause.", ORANGE)
    card(s, 8.95, 1.55, 3.82, 3.85, "Next calibration",
         "Re-measure camera and tag geometry, camera yaw and intrinsics. Check timestamp alignment. Estimate Q from repeated motion and R from independent bearing measurements before tuning the filter.")
    say(s, "The current Q and R are provisional assumptions. I would calibrate the physical geometry and sensor noise before expecting an EKF improvement.", y=6.10, h=.68)

    # 12 video / sources
    s = base("Demonstration video and project files", 12)
    box(s, .57, 1.52, 5.92, 3.79, NAVY)
    txt(s, .88, 1.85, 5.25, .45, "ALL TRIAL ATTEMPTS", 23, WHITE, True)
    txt(s, .88, 2.50, 5.18, 1.32,
        "The YouTube Short combines phone footage and the robot camera side by side. It includes the setup attempts and the analyzed runs.", 19, WHITE)
    link(s, .89, 4.44, 5.2, "Open the YouTube video", VIDEO, 18, color=WHITE)
    card(s, 6.74, 1.52, 6.03, 3.79, "GitHub files to show if asked",
         "run_trial.py: motion command and capture\nekf.py: prediction, bearing and correction\nanalyze.py: replay and comparison\nconfig.json: tag, camera and noise settings\nresults/summary.csv: eight-trial numbers")
    link(s, 6.91, 5.44, 5.55, "Open the Phase 4 GitHub folder", REPO, 15)
    say(s, "I can open the video here, or show the code directly from GitHub. The final report and trial data are in the same Phase 4 folder.", y=6.12, h=.67)

    # 13 questions
    s = base("Likely questions: short answers I can read", 13)
    card(s, .57, 1.42, 5.9, 1.92, "Did the EKF control the robot?",
         "No. drive_speed sends a fixed straight velocity. The EKF estimates the path afterward from recorded events.")
    card(s, 6.78, 1.42, 5.98, 1.92, "Why use an EKF?",
         "The bearing model depends nonlinearly on x, y and heading. The EKF linearizes it with the Jacobian H.", ORANGE)
    card(s, .57, 3.63, 5.9, 1.92, "Why did the EKF perform worse?",
         "The leftward bias suggests a calibration or geometry mismatch. Q and R were provisional; the experiment does not prove one cause.", ORANGE)
    card(s, 6.78, 3.63, 5.98, 1.92, "What counts as ground truth?",
         "I measured the final chassis center independently with a tape. I did not use odometry or EKF output as ground truth.")
    say(s, "My key conclusion is that the implementation runs and is testable, but these settings did not improve final-position accuracy.", y=6.13, h=.65)

    # Optional appendix for equation questions. Skip during a short talk.
    s = base("Backup: the Jacobians and noise values", 14,
             "Use this slide only if the professor asks for the matrix details")
    box(s, .57, 1.48, 6.08, 3.95, NAVY)
    txt(s, .84, 1.74, 5.5, 3.25,
        "Motion Jacobian F:\n[1   0   −sinθ·Δf − cosθ·Δl]\n[0   1    cosθ·Δf − sinθ·Δl]\n[0   0                     1]\n\nP⁻ = F P Fᵀ + Q", 17.8, WHITE)
    card(s, 6.94, 1.48, 5.82, 3.95, "Bearing Jacobian H",
         "Let dx = xT − xC, dy = yT − yC and r² = dx² + dy². Then H = [dy/r², −dx/r², (dy·dxC/dθ − dx·dyC/dθ)/r² − 1]. Q is diagonal from 7 mm, 7 mm and 0.5° per step. R = (3° in radians)².")
    link(s, .67, 5.59, 6.0, "F and Q: ekf.py lines 31–51", CODE+"ekf.py#L31-L51")
    link(s, 6.89, 5.59, 5.74, "H: ekf.py lines 18–29", CODE+"ekf.py#L18-L29")
    say(s, "F shows how a small heading error changes predicted x and y. H shows how the expected bearing changes with each state variable. Both are evaluated at the current estimate.", y=6.13, h=.64)

    path = OUT / "SCE672_Phase4_EKF_Presentation.pptx"
    prs.save(path)
    print(path)


if __name__ == "__main__":
    if sys.argv[-1] == "graphs":
        graphs()
    elif sys.argv[-1] == "deck":
        deck()
    else:
        raise SystemExit("Use graphs or deck")
