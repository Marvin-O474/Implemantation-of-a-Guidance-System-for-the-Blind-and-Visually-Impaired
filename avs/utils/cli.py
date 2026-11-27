import argparse
from dataclasses import dataclass
import sys
import os
import cv2 
######################## HANDLING TERMINAL PARAMETERS ##########################

#intialize input arguments as a dataclass
@dataclass
class Arguments:
    model_path: str
    img_source: str
    confidence_thresh: float

# Define and parse input argument gotten from command line
def parse_arguments():
    cli_argument  = argparse.ArgumentParser()
    cli_argument .add_argument('--model', help='Path to YOLO model file (example: "runs/detect/train/weights/best.pt")',
                    required=True)
    cli_argument .add_argument('--source', help='Image source, can be image file ("test.jpg"), \
                    image folder ("test_dir"), video file ("testvid.mp4"), or index of USB camera ("usb0")', 
                    required=True)
    cli_argument .add_argument('--thresh', help='Minimum confidence threshold for displaying detected objects (example: "0.4")',
                    default=0.5)

    args = cli_argument.parse_args()

#parse user inputs
    model_path = args.model
    img_source = args.source 
    confidence_thresh = args.thresh

    return Arguments(
        model_path,
        img_source,
        confidence_thresh
        )

#check if the model file exists and is valid
def validate_model(model_path):
    if(not os.path.exists(model_path)):
        print('ERROR: Model path is invalid or model was not found. Make sure the model filename was entered correctly')
        sys.exit(0)


######################## HANDLING CAMERA SOURCE ##########################

def initialize_camera(img_source):
    #parse input to determine if the source is USB camera or pi_cam.
    if 'usb' in img_source:
        source_type = 'usb'
        usb_idx = int(img_source[3:])
    elif 'picamera' in img_source:
        source_type = 'picamera'
    else:
        print(f'Input {img_source} is invalid. Please try again')
        sys.exit(0)

# Intilize image source
    if source_type == 'usb':  
        cap = cv2.VideoCapture(usb_idx) # pyright: ignore[reportPossiblyUnboundVariable]
    elif source_type == 'picamera':
        from picamera2 import Picamera2 # type: ignore
    # resW and resH are palceholder values and should be adjusted based on a camera and processing requirements 
        resW = 1280
        resH = 720
        cap = Picamera2()
        cap.configure(
        cap.create_video_configuration(
            main={"format": 'XRGB8888', "size": (resW, resH)}
        )
    )
        cap.start()

    return source_type,cap # type: ignore

