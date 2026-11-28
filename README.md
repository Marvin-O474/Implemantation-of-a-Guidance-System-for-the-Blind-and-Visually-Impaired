# Implementation of a Guidance System For Blind and Visually Impaired Individuals Using Computer Vision and Object Detection

AVS (Advanced Vision Systems) is used to describe the project throughout the repo. AVS runs on a Raspberry Pi. A fine-tuned `YOLOv11-seg` model segments obstacles in the live camera feed. The system:

- announces what it sees with text-to-speech (e.g. "2 chairs, bed and person"),
- finds the largest obstacle-free region and picks a target point inside it,
- reads an ultrasonic sensor and vibrates a motor when an obstacle is close and the user is not facing the free space,
- shows a monitoring window with detections, the free-space mask and system status.

Video demonstration: https://drive.google.com/file/d/1OJg3bnEQ_tIw0uW7pJ9I0SLXBmLOBDJU/view?usp=sharing

Technical Documentation: https://drive.google.com/file/d/143UeLXs75ItC4hnuylOSlOZQcwSPVjww/view?usp=sharing

## Model and dataset

The model was fine-tuned on roughly 9000 samples across the 60 classes in [data/classes.txt](data/classes.txt). Images came from COCO and Open Images (OID) through `fiftyone`. Training ran on Kaggle.

- [training/notebooks/DCP.ipynb](training/notebooks/DCP.ipynb): data collection and preprocessing (download, class balancing, merge, export).
- [training/notebooks/Training.ipynb](training/notebooks/Training.ipynb): train/validation split and YOLO training.

The trained model is in [models/model_v1/](models/model_v1/), with the weights at `models/model_v1/runs/segment/train/weights/best.pt`.

## Setup

On the Raspberry Pi:

```
sudo apt install espeak python3-picamera2 python3-rpi-lgpio
pip install -e .
```

`python3-rpi-lgpio` provides the `RPi.GPIO` module on the Pi 5. If you use a virtual environment, create it with `--system-site-packages` so it can see the apt packages.

Optional extras: `pip install -e ".[train]"` for the training notebooks, `pip install -e ".[dev]"` for ruff.

## Running

```
avs --model models/model_v1/runs/segment/train/weights/best.pt --source usb0
avs --model models/model_v1/runs/segment/train/weights/best.pt --source picamera
```

`python -m avs` works the same way as `avs`. `--source` takes `usb<N>` (USB camera N) or `picamera`. Press `q` in the window to quit.

The program needs the Pi hardware (`RPi.GPIO`, the ultrasonic sensor and the motor) to run.

## Layout

```
avs/
  main.py         main loop and entry point (the `avs` command)
  __main__.py     lets `python -m avs` run main()
  hardware/
    actuator/     haptic.py: vibration motor control
    sensor/       ultrasonic.py: ultrasonic distance sensor
  logic/
    nav_logic.py     obstacle mask and free-space centroid
    speech_logic.py  spoken announcements via espeak
  utils/
    cli.py        command-line arguments and camera setup
    display.py    status text on the monitoring window
data/             classes.txt and the dataset link
models/           trained model and training results
training/         notebooks
```
