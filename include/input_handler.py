import argparse
from dataclasses import dataclass
import sys
import os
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


