# Controls vibration motors based on ultrasonic reading and centroid position

import RPi.GPIO as GPIO

def drive_motor(vibrate):
    #Setting up Vibration Motor 
    GPIO.setmode(GPIO.BCM)
    GPIO_MOTOR = 17
    GPIO.setup(GPIO_MOTOR, GPIO.OUT) 
    
    if vibrate:
        # Turn motor on
        GPIO.output(GPIO_MOTOR, GPIO.HIGH)
    else:
        # Turn motor off
        GPIO.output(GPIO_MOTOR, GPIO.LOW)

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
    alignment_tolerance = int (0.08 * frame_width) # pixels
    
    # Check if facing the centroid (within tolerance)
    facing_centroid = abs(centroid_x - frame_center_x) <= alignment_tolerance
    
    # Check if obstacle is within threshold distance
    obstacle_close = distance <= vibration_threshold
    
    # Vibrate only when NOT facing centroid AND obstacle is close
    vibrate = (not facing_centroid) and obstacle_close
    
    drive_motor(vibrate)
    
    return vibrate, facing_centroid, obstacle_close