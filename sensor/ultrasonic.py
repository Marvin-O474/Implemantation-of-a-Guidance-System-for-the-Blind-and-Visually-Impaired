import RPi.GPIO as GPIO
import time 

class Ultraasonic:
    def __init__(self,trig_pin= 27, echo_pin= 23, distance = 100):
        self.distance = distance 
        # initialize GPIO pins for ultrasonic sensor
        GPIO.setmode(GPIO.BCM)
        self.trig_pin = trig_pin
        self.echo_pin = echo_pin
        GPIO.setup(self.trig_pin, GPIO.OUT)
        GPIO.setup(self.echo_pin, GPIO.IN)
        GPIO.output(self.trig_pin, GPIO.LOW)
        time.sleep(2)

    def calc_distance(self):
         # Send a 10µs pulse to Trigger pin
         GPIO.output(self.trig_pin, GPIO.HIGH)
         time.sleep(0.00001) 
         GPIO.output(self.trig_pin, GPIO.LOW)

         # Wait for Echo pin to go high with timeout
         timeout = time.time() + 0.04  # 40ms timeout
         while GPIO.input(self.echo_pin) == 0:
             start_time = time.time()
             if time.time() > timeout:
                 print("Timeout waiting for Echo high")
                 break
         
         # Wait for Echo pin to go low with timeout
         timeout = time.time() + 0.04  # 40ms timeout
         while GPIO.input(self.echo_pin) == 1:
             bounce_back_time = time.time()
             if time.time() > timeout:
                 print("Timeout waiting for Echo low")
                 break
         
         # Calculate pulse duration
         pulse_duration = bounce_back_time - start_time
         
         # Calculate distance (speed of sound = 34300 cm/s; divide by 2 for a one-way trip)
         distance = round(pulse_duration * 17150, 2)
        
         return distance
         
             

      

    






