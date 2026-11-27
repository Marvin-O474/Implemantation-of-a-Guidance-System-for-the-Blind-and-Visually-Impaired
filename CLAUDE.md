# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Working rules

- Before making any change, read the current state of the whole project first: the current branch, `git status` (including untracked and deleted files), the file tree, `.gitignore`, and every file the change touches or that references it. Do not assume the state matches earlier sessions.
- anytime you are trying to use any package or tool check always check if the tool or package has being installed and what version has been intalled before making a decision or running a command.

## Project

AVS is an assistive navigation system for visually impaired users, running on a Raspberry Pi. A YOLOv11 segmentation model processes live camera frames. The system announces detected objects by speech, finds the largest obstacle-free region, and drives a vibration motor to steer the user toward it. `training/` holds the dataset preparation and training work (COCO + Open Images via fiftyone, trained on Kaggle) for the 60 classes in `data/classes.txt`.

## Commands

```
pip install -e ".[dev]"            # dev machine; ".[pi]" on the Pi (plus apt: espeak, python3-picamera2)
pytest                              # all tests; pytest config adds src/ to the path, no install needed
pytest tests/test_navigation.py::test_decide   # single test
ruff check .
python -m avs --model models/best.pt --source usb0   # or picamera, a video file, an image or image folder
```

Runtime flags: `--thresh`, `--config <yaml>`, `--no-display`, `--no-speech`, `-v`. Press `q` in the window to quit.

## Architecture

`src/avs/app.py::run` is the only place that wires components together. For each frame:

camera `read()` → `Detector.detect` (YOLO; labels + instance masks) → every Nth frame `build_announcement` → `Speaker.say` → `Ultrasonic.measure_cm` → `build_obstacle_mask` → `find_free_space_target` → `decide` → `VibrationMotor.set` → overlay drawing.

Design rules that keep this working:

- **Pure logic vs hardware.** `navigation/` and `speech/announcer.py` are pure functions with no hardware or ultralytics imports, and they are what the tests cover. Hardware access lives only in `hardware/`, `camera/picamera.py`, `speech/tts.py` and `perception/detector.py`. Keep new logic on the pure side so it stays testable on Windows.
- **GPIO.** `hardware/gpio.load_gpio()` is the only importer of `RPi.GPIO`. It sets BCM mode once and returns a `FakeGPIO` when not on a Pi. Components receive the gpio object through their constructor. `app.run` calls `cleanup()` once in its `finally` block.
- **Camera sources** all implement `read() -> frame | None` and `close()` (`camera/base.py`), and `camera.open_source` picks one from the `--source` string. `picamera2` is imported lazily so other sources work off the Pi.
- **"None" means "no value".** `measure_cm()` returns None on echo timeout, and that does not count as an obstacle. `find_free_space_target()` returns None when there is no free space, and the motor then stays off.
- **Configuration** is frozen dataclasses in `config.py`. `config/default.yaml` overrides them section by section, and CLI flags override both. Unknown YAML keys raise an error. Add new tunables to both the dataclass and the YAML file.

## Notes

- The ultrasonic TRIG pin is 27 in config, but the original `PAM.py` (in the `legacy` remote's history) used GPIO 4. Confirm against the wiring before changing it.
- YOLO masks are resized straight to frame size with nearest-neighbour, ignoring letterbox padding, as in the original code.
- `training/notebooks/` hold hard-coded Windows/Kaggle paths.
