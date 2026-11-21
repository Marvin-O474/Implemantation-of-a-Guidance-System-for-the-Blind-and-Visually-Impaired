# Implementation of a Guidance System For Blind and Visually Impaired Individuals Using Computer Vision and Object Detection

AVS runs on a Raspberry Pi. A fine-tuned `YOLOv11-seg` model segments obstacles in the live camera feed. The system:

- announces what it sees with text-to-speech (e.g. "2 chairs, bed and person"),
- finds the largest obstacle-free region and picks a target point inside it,
- reads an ultrasonic sensor and vibrates a motor when an obstacle is close and the user is not facing the free space,
- shows a monitoring window with detections, the free-space mask and system status.

Video demonstration: https://drive.google.com/file/d/1OJg3bnEQ_tIw0uW7pJ9I0SLXBmLOBDJU/view?usp=sharing

## Model and dataset

The model was fine-tuned on roughly 9000 samples across the 60 classes in [data/classes.txt](data/classes.txt). Images came from COCO and Open Images (OID) through `fiftyone`. Training ran on Kaggle.

- [training/notebooks/DCP.ipynb](training/notebooks/DCP.ipynb): data collection and preprocessing (download, class balancing, merge, export).
- [training/notebooks/Training.ipynb](training/notebooks/Training.ipynb): train/validation split and YOLO training.
- [training/scripts/](training/scripts/): the COCO-to-YOLO conversion and label checks from DCP, as reusable scripts.

Put trained weights in `models/` (ignored by git).

## Setup

On the Raspberry Pi:

```
sudo apt install espeak python3-picamera2
pip install -e ".[pi]"
```

On a development machine (no hardware; GPIO is replaced with a stand-in):

```
pip install -e ".[dev]"
```

## Running

```
python -m avs --model models/best.pt --source usb0
python -m avs --model models/best.pt --source picamera
python -m avs --model models/best.pt --source path/to/video.mp4
python -m avs --model models/best.pt --source path/to/images/
```

Options: `--thresh 0.4`, `--config my.yaml`, `--no-display`, `--no-speech`, `-v`. Press `q` in the window to quit.

Pins, thresholds, camera resolution and speech settings are in [config/default.yaml](config/default.yaml).

## Tests

```
pytest
```

The tests cover navigation, guidance, speech text and config. They need only `numpy`, `opencv-python`, `pyyaml` and `pytest`.

## Layout

```
src/avs/
  app.py          main loop
  cli.py, config.py
  camera/         USB, Pi camera, video and image sources behind one read()/close() interface
  perception/     YOLO wrapper
  navigation/     obstacle mask, free-space target, vibrate decision (pure logic)
  hardware/       GPIO (with FakeGPIO off the Pi), ultrasonic sensor, vibration motor
  speech/         announcement text and espeak playback
  ui/             monitoring window drawing
training/         notebooks and dataset scripts
tests/
```
