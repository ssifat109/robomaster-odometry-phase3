# Phase 5 field-day checklist

## Before the robot is connected

- [ ] Use AprilTag 36h11 IDs 1, 2, 3 printed with 140 mm black squares. Put Tag 1 at the path centre, Tag 2 to robot-left, Tag 3 to robot-right. Mark the three **centres** on a flat, matte backing board.
- [ ] Target the PDF's example layout: `D=2.400 m`, `y2=+0.600 m`, `y3=-0.450 m` if your room permits. Use about a 1.3 m board and check that its surface covers the ToF cone.
- [ ] Square the board to the path; mark start and halfway floor positions. Keep tags fixed for all five trials.
- [ ] Measure the signed ToF-sensor-to-camera forward offset in metres. Positive means ToF lies ahead of camera. Record board surface and sensor height.
- [ ] Connect Ubuntu or WSL PC to EP Core AP Wi-Fi. Install with `bash setup_ubuntu.sh` if needed, then run `source ~/.venvs/robomaster5/bin/activate` in the terminal used for capture.

## Stationary checks and separate calibrations

- [ ] Confirm a working non-camera distance sensor. The current EP Core has no ToF module; all four SDK channels reported 0 mm. The manual tape fallback is a documented deviation that needs TA acceptance for a compliant submission.
- [x] At halfway, check camera focal length using Tag 1's 0.14 m square and tape camera-to-tag distance 0.85 m: measured `alpha=613.48 px`. Saved in `data/calibration/camera_focal_check.json`.
- [x] Collect 200 complete stationary halfway frames using this camera calibration: saved in `data/calibration/bearing_frames.json`.
- [ ] Run `python preflight.py` at the start. It requires **five frames containing all three tags simultaneously**, plus ToF and odometry. Repeat from halfway, placing the robot by hand.
- [ ] At halfway, collect 200 stationary complete frames: `python collect_calibration.py bearing`.
- [ ] With the same board square to the ToF, take 50 readings at each of three tape-measured distances spanning planned D: `python collect_calibration.py range --tape-m ACTUAL_DISTANCE` each time.
- [ ] Do three **separate** straight calibration drives of about D/2 with `python collect_travel_calibration.py --target-m 1.2` (use actual approximate D/2). The script prompts for independent tape displacement after each and writes `data/calibration/travel.csv`.
- [ ] Run `python calibrate.py`. Inspect range bias by distance and record its interpretation. Do not treat the five scored trials as calibration trials.

## Five scored trials

- [ ] Return camera to the same start mark and heading each time. Keep the board fixed, room evenly lit, and path clear. Have a person ready to stop the robot.
- [ ] Run `python capture.py --output data/trials/trial_1.json --sensor-ahead-camera-m MEASURED_OFFSET --video`, changing the trial number each run. The command asks again before movement.
- [ ] Confirm each JSON has at least five complete start frames, five halfway frames, a ToF reading and odometry travel. Retake an aborted trial; the script will not overwrite its files.
- [ ] Run `python analyze.py` **before** entering tape-measured tag-to-tag distances. Keep these independent from the estimator.
- [ ] Tape the three centre-to-centre distances after estimation and enter them in `data/tape_distances.csv`; rerun analysis, plot each trial and run `python build_report.py`.
- [ ] Film the physical drive and measurement. The optional robot MP4 shows the camera view. Add a labelled setup photograph, GitHub URL and course YouTube link to the final report.

## If preflight misses a tag

Check 720p stream, illumination, focus, print contrast, camera direction and whether all three tags are in the picture. These 140 mm prints were detected in the supplied photo at 720p resolution, but that does not establish detection at 2.4 m by the robot. If needed, print larger AprilTag 36h11 IDs 1/2/3 with the same ID pattern and preserve the board geometry. Do not start a scored drive until both viewpoints pass preflight.
