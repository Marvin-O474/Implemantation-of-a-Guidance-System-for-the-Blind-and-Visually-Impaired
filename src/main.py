# import necessary libraries 
import os 
import sys
import argparse
import glob 
import time
import subprocess
import RPi.GPIO as GPIO
import cv2 
import numpy as np
from ultralytics import YOLO
import threading
from queue import Queue

# Define and parse user input argument 
parser = argparse.ArgumentParser()
parser.add_argument('--model', help='Path to YOLO model file (example: "runs/detect/train/weights/best.pt")',
                    required=True)
parser.add_argument('--source', help='Image source, can be image file ("test.jpg"), \
                    image folder ("test_dir"), video file ("testvid.mp4"), or index of USB camera ("usb0")', 
                    required=True)
parser.add_argument('--thresh', help='Minimum confidence threshold for displaying detected objects (example: "0.4")',
                    default=0.5)
parser.add_argument('--resolution', help='Resolution in WxH to display inference results at (example: "640x480"), \
                    otherwise, match source resolution',
                    default=None)
parser.add_argument('--record', help='Record results from video or webcam and save it as "demo1.avi". Must specify --resolution argument to record.',
                    action='store_true')

args = parser.parse_args()

#parse user inputs
model_path = args.model
img_source = args.source 
min_thresh = args.thresh
user_res = args.resolution 
record = args. record

#check if the model file exists and is valid
if(not os.path.exists(model_path)):
    print('ERROR: Model path is invalid or model was not found. Make sure the model filename was entered correctly')
    sys.exit(0)

#load the model into memory and get the label map 
model = YOLO(model_path, task="segment")
labels = model.names

#parse input to determine if the source is a file, folder, video or USB camera.

img_ext_list = ['.jpg','.JPG','.jpeg','.JPEG','.png','.PNG','.bmp','.BMP']
vid_ext_list = ['.avi','.mov','.mp4','.mkv','.wmv']

if os.path.isdir(img_source):
    source_type = 'folder'
elif os.path.isfile(img_source):
    _, ext = os.path.splitext(img_source)
    if ext in img_ext_list:
        source_type = 'image'
    elif ext in vid_ext_list:
        source_type = 'video'
    else: 
        print(f'file extention (ext) is not supported')
        sys.exit(0)
elif 'usb' in img_source:
    source_type = 'usb'
    usb_idx = int(img_source[3:])
elif 'picamera' in img_source:
    source_type = 'picamera'
    picam_idx = int(img_source[8:])
else:
    print(f'Input {img_source} is invalid. Please try again')
    sys.exit(0)

# Parse user-specified display resolution
resize = False
if user_res:
    resize = True
    resW, resH = int(user_res.split('x')[0]), int(user_res.split('x')[1])

if record:
    if source_type not in ['video','usb']:
        print('Recording only works for video and camera sources. Please try again')
        sys.exit(0)
    if not user_res:
        print('Please specify resolution to record vidio at.')
        sys.exit(0)

        # set up recording
        record_name = 'demo1.avi'
        record_fps = 30
        recorder = cv2.VideoWriter(record_name, cv2.VideoWriter_fourcc(*'MJPG'),record_fps, (resW,resH))
    
#load or intilize image source
if source_type == 'image':
    imgs_list = [img_source]
elif source_type == 'folder':
    imgs_list = []
    filelist = glob.glob(img_source + '/*')
    for file in filelist:
        _, file_ext = os.path.splitext(file)
        if file_ext in img_ext_list:
            imgs_list.append(file)
elif source_type == 'video' or source_type == 'usb':

    if source_type == 'video': cap_arg = img_source
    elif source_type == 'usb': cap_arg = usb_idx
    cap = cv2.VideoCapture(cap_arg)

    # Set camera or video resolution if specified by user
    if user_res:
        ret = cap.set(3, resW)
        ret = cap.set(4, resH)

elif source_type == 'picamera':
    from picamera2 import Picamera2
    cap = Picamera2()
    cap.configure(cap.create_video_configuration(main={"format": 'XRGB8888', "size": (resW, resH)}))
    cap.start()


def generate_centroid_on_mask(binary_mask):
    # Convert to uint8 and invert: free space=255, obstacles=0
    mask_uint8 = (binary_mask * 255).astype(np.uint8)
    inverted_mask = cv2.bitwise_not(mask_uint8)
    
    # Find connected components
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        inverted_mask, connectivity=8
    )
    
    if num_labels < 2:  # Only background exists
        print("No free space regions detected")
        return cv2.cvtColor(mask_uint8, cv2.COLOR_GRAY2BGR)
    
    # Find largest region (skip background label 0)
    max_area = -1
    max_label = -1
    for label in range(1, num_labels):
        area = stats[label, cv2.CC_STAT_AREA]
        if area > max_area:
            max_area = area
            max_label = label
    
    # Get centroid (x,y)
    cx, cy = centroids[max_label]
    
    # Verify centroid is in free space
    cx_int, cy_int = int(round(cx)), int(round(cy))
    if labels[cy_int, cx_int] != max_label:
        # Find closest free space point if centroid falls in obstacle
        points = np.column_stack(np.where(labels == max_label))
        distances = ((points - [cy_int, cx_int])**2).sum(axis=1)
        closest_idx = np.argmin(distances)
        cy_int, cx_int = points[closest_idx]
    
    # Create visualization
    overlay = cv2.cvtColor(mask_uint8, cv2.COLOR_GRAY2BGR)
    cv2.circle(overlay, (cx_int, cy_int), 5, (0, 0, 255), -1)
    
    # Add info text
    text = f"Centroid: ({cx_int}, {cy_int})"
    cv2.putText(overlay, text, (cx_int + 10, cy_int - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    cv2.putText(overlay, f"Regions: {num_labels-1}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    return overlay, cx_int, cy_int 

# enabling Text-to-Speech (TTS) engine using espeak via subprocess
# Variables for managing TTS Engine
# Implementing TTS on a separate thread for unhindered delivery 
tts_lock = threading.Lock()
is_speaking = False
last_spoken_time = 0
speech_interval = 1.0  # Minimum interval between speech announcements (seconds)
espeak_process = None  # Track the current espeak subprocess

#Clean label text for better TTS pronunciation
def clean_label(label_str):
    label_str = label_str.replace('_', ' ')
    return ''.join(char for char in label_str if char.isalnum() or char.isspace())

#to manage speech
def speak_current_detections(detections):
    """Speak current detections with counts, e.g., '3 chairs, bed and person'"""
    global is_speaking, last_spoken_time, espeak_process
    
    current_time = time.time()
    
    # Skip if we spoke too recently (throttling)
    if current_time - last_spoken_time < speech_interval:
        return
        
    # Skip if currently speaking (avoid overlap)
    with tts_lock:
        if is_speaking:
            return
        is_speaking = True
    
    try:
        if detections is not None and detections.cls is not None:
            # Count occurrences of each label
            label_counts = {}
            for i in range(len(detections.cls)):
                cls = int(detections.cls[i].item())
                raw_label = labels[cls]
                cleaned_label = clean_label(raw_label)
                label_counts[cleaned_label] = label_counts.get(cleaned_label, 0) + 1
            
            if label_counts:
                # Create detailed announcement with counts
                announcement_parts = []
                
                for label, count in label_counts.items():
                    if count == 1:
                        announcement_parts.append(label)
                    else:
                        announcement_parts.append(f"{count} {label}s")
                
                # Format the final announcement
                if len(announcement_parts) == 1:
                    tts_text = announcement_parts[0]
                elif len(announcement_parts) == 2:
                    tts_text = f"{announcement_parts[0]} and {announcement_parts[1]}"
                else:
                    # For 3 or more items: "item1, item2, item3 and item4"
                    tts_text = ", ".join(announcement_parts[:-1]) + f" and {announcement_parts[-1]}"
                
                # Speak using espeak via subprocess (blocking call for synchronization)
                espeak_process = subprocess.run(
                    ['espeak', '-s', '180', '-a', '200', tts_text],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                last_spoken_time = current_time
                
    finally:
        with tts_lock:
            is_speaking = False

#Launch TTS in separate thread to avoid blocking main loop
def async_speak_detections(detections):
    tts_thread = threading.Thread(target=speak_current_detections, args=(detections,), daemon=True)
    tts_thread.start()

#define motor control 
def control_vibration_motor(centroid_x, frame_width, distance, vibration_threshold=100):
    """
    Control vibration motor based on centroid alignment and obstacle distance
    
    Args:
        centroid_x: X-coordinate of the centroid
        frame_width: Width of the frame
        distance: Distance to closest obstacle in cm
        vibration_threshold: Distance threshold for vibration (default 100cm)
    """
    # Calculate frame center
    frame_center_x = frame_width // 2
    
    # Define "facing centroid" tolerance (adjust as needed)
    alignment_tolerance = 50  # pixels
    
    # Check if facing the centroid (within tolerance)
    facing_centroid = abs(centroid_x - frame_center_x) <= alignment_tolerance
    
    # Check if obstacle is within threshold distance
    obstacle_close = distance <= vibration_threshold
    
    # Vibrate only when NOT facing centroid AND obstacle is close
    should_vibrate = (not facing_centroid) and obstacle_close
    
    if should_vibrate:
        # Turn motor on
        GPIO.output(GPIO_MOTOR, GPIO.HIGH)
    else:
        # Turn motor off
        GPIO.output(GPIO_MOTOR, GPIO.LOW)
    
    return should_vibrate, facing_centroid, obstacle_close



#settting up GPIO pins for ultrasonic sensor and motor
# Set GPIO mode to BCM
GPIO.setmode(GPIO.BCM)

#For Ultrasonic sensor
GPIO_TRIG = 27
GPIO_ECHO = 23

# Set up GPIO pins
GPIO.setup(GPIO_TRIG, GPIO.OUT)
GPIO.setup(GPIO_ECHO, GPIO.IN)

# Ensure Trigger pin is low
GPIO.output(GPIO_TRIG, GPIO.LOW)

# Allow sensor to settle
time.sleep(2)

#Setting up Vibration Motor 
GPIO_MOTOR = 17
GPIO.setup(GPIO_MOTOR, GPIO.OUT)


# Main processing loop
frame_count = 0
speak_every_n_frames = 15  # Speak every N frames to reduce frequency

#loop through the video frames
while cap.isOpened():
    #read a frame from the video 
    success, frame = cap.read()

    if success:
        start = time.perf_counter()
        # Run inference on the frame  
        results = model(frame)
        end = time.perf_counter()
        total_time = end - start 
        fps = 1 / total_time 

        # Handle TTS with reduced frequency and better synchronization
        detections = results[0].boxes
        frame_count += 1
        
        # Only speak on certain frames to reduce audio overlap
        if frame_count % speak_every_n_frames == 0:
            async_speak_detections(detections)

        # measure distance using ultrasonic sensor 
        # Send a 10µs pulse to Trigger pin
        GPIO.output(GPIO_TRIG, GPIO.HIGH)
        time.sleep(0.00001)  # 10 microseconds
        GPIO.output(GPIO_TRIG, GPIO.LOW)

        # Wait for Echo pin to go high with timeout
        timeout = time.time() + 0.04  # 40ms timeout
        while GPIO.input(GPIO_ECHO) == 0:
            start_time = time.time()
            if time.time() > timeout:
                print("Timeout waiting for Echo high")
                break

        # Wait for Echo pin to go low with timeout
        timeout = time.time() + 0.04  # 40ms timeout
        while GPIO.input(GPIO_ECHO) == 1:
            bounce_back_time = time.time()
            if time.time() > timeout:
                print("Timeout waiting for Echo low")
                break

        # Calculate pulse duration
        pulse_duration = bounce_back_time - start_time

        # Calculate distance (speed of sound = 34300 cm/s; divide by 2 for one-way trip)
        distance = round(pulse_duration * 17150, 2)
        

        # binary mask generation 
        binary_mask = np.zeros(frame.shape[:2], dtype=np.uint8)  # black mask
        masks = results[0].masks
        if masks is not None and masks.data is not None:
            for m in masks.data:
                m_np = m.cpu().numpy().astype(np.uint8) * 255
                m_np_resized = cv2.resize(m_np, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST)  # resize to match frame size
                binary_mask = cv2.bitwise_or(binary_mask, m_np_resized)
        # Ensure the mask is binary: 0 for free space, 1 for obstacles
        binary_mask = (binary_mask > 0).astype(np.uint8)
    

        # determine centroid
        centroid_image, centroid_x, centroid_y = generate_centroid_on_mask(binary_mask)

      # Control vibration motor based on centroid alignment and distance
        if centroid_x is not None:
            is_vibrating, facing_centroid, obstacle_close = control_vibration_motor(
                centroid_x, frame.shape[1], distance, vibration_threshold=100
            )
        else:
            is_vibrating = False
            facing_centroid = False
            obstacle_close = distance <= 100


        #visulize the results on the frame
        annotated_frame = results[0].plot() 
        #show FPS on frame 
        cv2.putText(annotated_frame, f'FPS:{int(fps)}',  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        #show distance on the frame 
        cv2.putText(annotated_frame, f'Distance to The Closet Obstacle: {int(distance)}cm', (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2)

        # Add speaking status indicator
        speaking_status = "Speaking" if is_speaking else "Ready"
        cv2.putText(annotated_frame, f'TTS: {speaking_status}', (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Add vibration status indicators
        vibration_status = "VIBRATING" if is_vibrating else "Off"
        cv2.putText(annotated_frame, f'Motor: {vibration_status}', (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255) if is_vibrating else (0, 255, 0), 2)
        
        alignment_status = "ALIGNED" if facing_centroid else "Off-Center"
        cv2.putText(annotated_frame, f'Alignment: {alignment_status}', (10, 190), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0) if facing_centroid else (255, 0, 0), 2)
        
         # Draw center line and centroid indicator on main frame
        if centroid_x is not None:
            frame_center_x = frame.shape[1] // 2
            # Draw vertical center line
            cv2.line(annotated_frame, (frame_center_x, 0), (frame_center_x, frame.shape[0]), (255, 255, 0), 2)
            # Draw line to centroid
            cv2.line(annotated_frame, (frame_center_x, frame.shape[0]//2), (centroid_x, centroid_y), (0, 255, 255), 3)
            # Draw centroid point on main frame
            cv2.circle(annotated_frame, (centroid_x, centroid_y), 8, (0, 0, 255), -1)

        # show results window 
        cv2.imshow('YOLOv11 Inference', annotated_frame)
        cv2.imshow('Binary Mask with centroid', centroid_image)  # Show binary mask with centroid window

        #break the loop if q is pressed 
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break 
    else:
        break
        
# Clean shutdown
GPIO.cleanup()  
cap.release()
cv2.destroyAllWindows()