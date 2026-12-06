# SCE-672 Phase 5: three tags, bearing and range

This folder contains the Phase 5 implementation and experiment artifacts. The camera at the start defines `(0,0)`, `+x` forward, and `+y` left. Tag 1 is `(D,0)` and Tags 2/3 are `(D,y2)` and `(D,y3)`. The ToF measures the **flat board** centred on Tag 1, not the marker. `sensor_ahead_camera_m` is positive when the ToF sits ahead of the camera: `D_r = ToF + offset - measured_bias`.

## Before moving the robot

1. Mount the photographed 140 mm AprilTag 36h11 IDs 1/2/3 on one straight, flat, matte board. The PDF's suggested centres (+0.600 m and -0.450 m relative to Tag 1) need a board at least 1.2 m wide to include the 14 cm prints; about 1.3 m gives a small margin. Their centres must be collinear; square the board to the path. The broad backing board is essential because the ToF beam measures the board surface, not a 14 cm tag or the floor. Use even indoor light.
2. Put the robot 1.6-2.6 m from the tag line, facing Tag 1, with Tags 2/3 no farther than `D/4` either side. Confirm all three appear at start and halfway. Keep a clear path.
3. Measure the signed horizontal ToF-to-camera offset and enter it when prompted. Use the **same** board and sensor geometry in calibration and trials.
4. Connect the laptop to the EP Core. Default connection is AP as in Phase 4; for STA run the Python command with `--conn-type sta`. Phase 4's SDK connection and video compatibility files are included.
5. Run `setup_windows.bat` on Windows for offline checks, analysis and report generation; it creates `.venv-win`. On Ubuntu or WSL run `bash setup_ubuntu.sh`, then `source ~/.venvs/robomaster5/bin/activate` before the commands below. The Ubuntu environment lives in the Linux home folder so it cannot conflict with Windows. The DJI SDK's `netifaces` dependency needs Microsoft C++ Build Tools on this Windows PC, so the default Windows setup omits robot-only packages. `setup_robot_windows.bat` is available if you later install those build tools and want to control the robot from Windows.
6. Run `preflight.bat` or `python preflight.py` **while stationary** at the start and again at the intended halfway position. It must see AprilTag IDs 1/2/3, ToF, and odometry before any drive. The default is OpenCV's AprilTag detector; `--detector dji` is available only if you switch to DJI-compatible markers.
   The SDK exposes four ToF channels. Preflight prints all four; select the channel physically pointing at the board with `--tof-index 0`, `1`, `2`, or `3` in preflight, calibration and capture. A reading of 0 mm is invalid and must be fixed before moving.

## Validate without robot

Run `check_offline.bat` (Windows) or `python -m unittest discover -s tests -v` followed by `python worked_example.py` in the activated Ubuntu environment. These check the assignment's K11-K24 numerical example, its 100-pass result, the scalar gate, and the synthetic file pipeline. No robot is needed.

## Separate calibration runs

1. At halfway, stationary, collect at least 200 complete marker frames: `collect_calibration.bat` option 1, or `python collect_calibration.py bearing`.
2. With the board at each of three **tape-measured** distances spanning the planned `D`, collect 50 ToF samples. Run option 2 three times or `python collect_calibration.py range --tape-m 2.0` with your actual tape distance. This appends to `data/calibration/range.csv`.
3. Run **three separate straight drives** of about `D/2` using `python collect_travel_calibration.py --target-m 1.2` on Ubuntu (replace 1.2 with your approximate D/2). The script stops by odometry, then prompts for an independent tape measurement after each run. It writes `data/calibration/travel.csv`. Keep these distinct from the five scored trials.
4. Run `calibrate_noise.bat` or `python calibrate.py`. Review the three range biases; if they vary substantially by distance, do not assume one global correction. The script writes `data/noise.json`. The estimator uses full errors, not standard errors of means.

## Five scored trials

Run `capture_trial.bat` for trials 1-5, or on Ubuntu:

```bash
python capture.py --output data/trials/trial_1.json --sensor-ahead-camera-m 0.08 --video
```

Replace `0.08` with the **measured signed offset**. The program takes start marker/ToF bursts, checks corrected range, prompts before driving, stops using odometry at half the corrected initial range, then takes a halfway marker burst. `--video` saves the robot-camera view as an MP4; also film the physical drive for the submission video. It refuses to drive if start data is insufficient and stops on stale odometry or timeout. Supervise the robot; the capture does not sense obstacles.

Only **after** estimates are produced, independently tape the three centre-to-centre tag distances for each trial into `data/tape_distances.csv`. Run `analyze_trials.bat` on Windows. On Ubuntu run `python analyze.py`, `python plot.py results/trial_1_estimate.json` for each trial, then `python build_report.py`. These write JSON estimates, `trial_summary.csv`, 95% ellipse PNGs, and an evidence-based Markdown report draft. The truth CSV is used only to score results, never by the estimator. Report signed and absolute errors for each pair.

## Important limits

- Current hardware check on the connected robot saw all three AprilTags together in over 200 frames and valid odometry, but all four SDK ToF channels returned 0 mm. The user confirmed no ToF module is installed. `python preflight.py --no-range-sensor` checks camera and odometry only. The software also has an explicit `--manual-range-m` tape fallback, but a tape reading must be labelled as such and does **not** meet the assignment's separate non-camera sensor requirement. Seek a laser/ultrasonic/ToF instrument or TA acceptance before treating a manual fallback as the final submission.
- At the tape-measured 0.85 m halfway point, an independent 30-frame check of Tag 1's known 0.14 m black-square width found `alpha=613.48 px` at 720p (`data/calibration/camera_focal_check.json`). Scripts now load this measured value by default, and the 200-frame bearing calibration was repeated with it. The side bearings imply 0.866 m and 0.873 m from the stated 0.40 m/0.30 m centre offsets, consistent with the tape placement. This single-tag calibration uses no scored tag-pair distance.
- The AprilTag video reader processes and records at 15 frames per second, following the TA's suggestion. The 200-frame bearing run therefore takes about 14 seconds.
- Five scored physical trials, calibration records, and the demonstration video are available. The robot had no ToF or other electronic range sensor, so the initial range used a tape-measure fallback; the assignment's non-camera range-sensor requirement remains unmet. The YouTube demonstration is https://youtu.be/AscSrpfpug8.
- The photographed tags are **AprilTag 36h11**. The 720p OpenCV pipeline uses `atan((640-u)/alpha)`, resolving `alpha` from `data/calibration/camera_focal_check.json` when present and otherwise falling back to the course value of 905 px. The saved experiment used the separate one-distance check, `alpha=613.485` px; this differs materially from 905 px and is documented as a likely scale-bias source, not a full camera-intrinsic calibration. OpenCV detected all three IDs in the setup image, but that does not establish their live range at every trial position.
- A tag centre away from the shared line, a board not square to the path, drift sideways, or a heading shift between viewpoints violates the filter model. Reposition and retake a trial rather than silently fitting it.
- The filter rejects a relative bearing when its scalar normalized innovation squared exceeds 3.84. It retains covariance cross terms when computing Tag 2-3 uncertainty.
- The TA screenshots show a previous direct-survey map with different geometry and no ToF; they are useful for odometry and field safeguards, but are not Phase 5 measurements.

## SDK reference

The API calls and normalized marker coordinates follow the [official RoboMaster Python SDK documentation](https://robomaster-dev.readthedocs.io/en/latest/python_sdk/robomaster.html).

## Phase 5 submission contents

The repository includes the implementation, worked-example test, calibration records, five raw trial logs, measured distances, summary CSV, map plots, setup photograph, and final report source and PDF. Video files and thumbnail artwork are kept out of GitHub. The demonstration video is available at https://youtu.be/AscSrpfpug8. The report documents that the non-camera range-sensor requirement remains unmet because this robot had no ToF or other electronic range sensor; the start range was measured with a tape.

The robot used for these trials had no non-camera range sensor installed. The initial range was tape-measured, so the experiment does not satisfy the assignment's non-camera sensor requirement; this limitation is documented rather than presented as a sensor measurement.
