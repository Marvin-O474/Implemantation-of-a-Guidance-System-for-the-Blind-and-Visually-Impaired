'''' AVS main program '''

from services.input_service import parse_arguments, validate_model, initialize_camera
from services.speech_service import Speech
from sensor.ultrasonic import Ultrasonic
from services.nav_logic import  generate_binary_mask, generate_centroid_on_mask
from actuator.haptic import control_vibration_motor
import time
import RPi.GPIO as GPIO
import cv2 
from ultralytics import YOLO


#parse model argument from terminal 
args = parse_arguments()

#check if the model file exists and is valid
validate_model(args.model_path)

#load the model into memory and get the label map 
model = YOLO(args.model_path, task="segment")
labels = model.names

source_type, cap = initialize_camera(args.img_source)


#initalize speech object
speech_system = Speech(labels=labels) 

#initalize ultrasonic sensor object 
sensor = Ultrasonic()


frame_count = 0
speak_every_n_frames = 15  # to reduce frequency

# Main processing loop
#loop through the video frames
while cap.isOpened():
    #read a frame from the video 
    success, frame = cap.read()
        
    if success:
        # Determine inference FPS - which it is the number of frame processed by the model per second. 
        start = time.perf_counter()
        results = model(frame)
        end = time.perf_counter()
        total_time = end - start 
        inference_fps = 1 / total_time 

        # Handle TTS with reduced frequency and better synchronization
        detections = results[0].boxes
        frame_count += 1
        
        # Only speak on certain frames to reduce audio overlap
        if frame_count % speak_every_n_frames == 0:
            speech_system.speak(detections)

        # Get distance from ultrasonic sensor
        distance = sensor.calc_distance()

        # generate binary mask
        binary_mask = generate_binary_mask(frame, results)

        # determine centroid
        centroid_image, centroid_x, centroid_y = generate_centroid_on_mask(binary_mask)

      # Control vibration motor based on centroid alignment and distance
        if centroid_x is not None:
            frame_width = frame.shape[1]
            is_vibrating, facing_centroid, obstacle_close = control_vibration_motor(
                centroid_x, frame_width, distance, vibration_threshold=100
            )
        else:
            is_vibrating = False
            facing_centroid = False
            obstacle_close = distance <= 100


        #visulize the results on the frame
        annotated_frame = results[0].plot() 
        #show FPS on frame 
        cv2.putText(annotated_frame, f'Inference FPS:{int(inference_fps)}',  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        #show distance on the frame 
        cv2.putText(annotated_frame, f'Distance to The Closet Obstacle: {int(distance)}cm', (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2)

        # Add speaking status indicator
        speaking_status = "Speaking" if speech_system.is_speaking else "Ready"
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
#consitional shutdoen based on cammera type 
if source_type == 'usb':
    cap.release()
elif source_type == 'picamera':
    cap.stop() 
cv2.destroyAllWindows()