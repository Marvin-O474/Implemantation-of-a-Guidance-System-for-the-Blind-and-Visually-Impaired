# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Working rules

- Before making any change, read the current state of the whole project first: the current branch, `git status` (including untracked and deleted files), the file tree, `.gitignore`, and every file the change touches or that references it. Do not assume the state matches earlier sessions.
- anytime you are trying to use any package or tool check always check if the tool or package has being installed and what version has been intalled before making a decision or running a command.

## Project

AVS is an assistive navigation system for visually impaired users, running on a Raspberry Pi. A YOLOv11 segmentation model processes live camera frames. The system announces detected objects by speech, finds the largest obstacle-free region, and drives a vibration motor to steer the user toward it. `training/` holds the dataset preparation and training work (COCO + Open Images via fiftyone, trained on Kaggle) for the 60 classes in `data/classes.txt`. The trained model is in `models/model_v1/`.

## Commands

```
pip install -e .                    # on the Pi, after: sudo apt install espeak python3-picamera2 python3-rpi-lgpio
pip install -e ".[dev]"             # adds ruff; ".[train]" adds fiftyone, pycocotools, tqdm for the notebooks
ruff check .
avs --model models/model_v1/runs/segment/train/weights/best.pt --source usb0   # or --source picamera; same as python -m avs
```

There are no tests. Running the program needs the Pi: `RPi.GPIO` is imported unconditionally in `avs/main.py` and `avs/hardware/`.

## Architecture

`avs` is a single package; `pyproject.toml` installs only `avs*` and maps the `avs` command to `avs.main:main`. Imports between modules are absolute (`from avs.logic.nav_logic import ...`), and only `avs/main.py` imports other project modules.

`avs.main.main()` parses arguments (`avs/utils/cli.py`), loads the YOLO model, opens the camera, then for each frame:

`cap.read()` → `model(frame)` → every 15th frame `Speech.speak(detections)` (`avs/logic/speech_logic.py`, espeak in a thread) → `Ultrasonic.calc_distance()` (`avs/hardware/sensor/ultrasonic.py`) → `generate_binary_mask` → `generate_centroid_on_mask` (`avs/logic/nav_logic.py`) → `control_vibration_motor` (`avs/hardware/actuator/haptic.py`) → `display_results` (`avs/utils/display.py`) and `cv2.imshow`.

The motor vibrates only when an obstacle is within 100 cm and the centroid is more than 8% of the frame width from the centre.

## Notes

- `--source` accepts only `usb<N>` or `picamera`. `--thresh` is parsed but not passed to the model.
- When there is no free space, `generate_centroid_on_mask` returns only the overlay image, not 3 values, so the unpacking in `main()` would raise.
- `calc_distance()` returns -1 on an echo timeout, which satisfies `distance <= 100` and counts as "obstacle close".
- `drive_motor` calls `GPIO.setmode`/`GPIO.setup` on every frame.
- The picamera path calls `cap.isOpened()` and `cap.read()`, which Picamera2 doesn't have, so it needs an adapter such as `capture_array()`.
- The ultrasonic TRIG pin defaults to 27 (`Ultrasonic(trig_pin=27, echo_pin=23)`), but the original `PAM.py` (in the `legacy` remote's history) used GPIO 4. Confirm against the wiring before changing it.
- YOLO masks are resized straight to frame size with nearest-neighbour, ignoring letterbox padding.
- `training/notebooks/` hold hard-coded Windows/Kaggle paths.
