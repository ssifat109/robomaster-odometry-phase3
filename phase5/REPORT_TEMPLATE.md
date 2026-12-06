# SCE-672 Project Phase 5 report

Student: **Shakib Al Sifat**  ID: **202613880**  Date: **[Phase 5 submission date]**

## Setup and coordinate frame

Insert labelled photograph/sketch. State board width, tag centre positions, tag marker size, board reflectivity, lighting, initial `D`, and signed ToF-to-camera offset. Origin: camera at start; `+x` forward, `+y` left. Describe whether the board and robot path were square.

## Sensors and separate calibration

Phase 4 720p horizontal calibration `alpha`: **[px]**. Show at least 200 stationary halfway frames and relative-bearing standard deviation for Tag 2 and Tag 3. Show three tape distances and 50 ToF readings each, the three biases, chosen correction, `sigma_r`, and three independent travel differences with `sigma_s`. Explain any use of the PDF's 5% fallback.

## Trial procedure and estimator

For each trial, record initial ToF range, corrected camera-to-line range, commanded half distance, odometry travel, start/halfway marker visibility and bearing bursts. State `x=(D,s,y2,y3)`, the four initial variances, relative-bearing model `atan2(yi,D-s)` at halfway and `atan2(yi,D)` at start, scalar gate `d2 <= 3.84`, and absence of motion/process noise after the drive.

## Results

Insert `results/trial_summary.csv`, each trial's tag plot, and the following table for all five trials:

| Trial | ToF m | travel m | D m | y2 m | y3 m | d12 estimate/tape/error m | d13 estimate/tape/error m | d23 estimate/tape/error m | rejected |
|---|---:|---:|---:|---:|---:|---|---|---|---:|
| 1 | | | | | | | | | |
| 2 | | | | | | | | | |
| 3 | | | | | | | | | |
| 4 | | | | | | | | | |
| 5 | | | | | | | | | |

For each pair report mean **absolute** error, mean **signed** error and range of signed errors. Include 95% ellipse plots, covariance based pair distance standard deviations, mean accepted `d2`, and rejection counts. Compare posterior `D` and `s` with corrected ToF and odometry.

## Discussion

Discuss scale bias in ToF/odometry, reference-point offsets, board alignment, tag-line collinearity, side drift, heading changes, marker visibility, lighting, measured uncertainty, and whether error ranges support the uncertainty claim. Explicitly identify model assumptions that the hardware did not satisfy.

## Submission links

GitHub repository: **[link]**  Course YouTube video: **[link]**. Video should show marker detection, ToF measurement, half-distance drive and resulting estimates.
