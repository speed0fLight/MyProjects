# Import
import RPi.GPIO as GPIO
import time
from time import sleep

PIN1 = 23

GPIO.setmode(GPIO.BCM)



# Setup pins
GPIO.setup(PIN1, GPIO.OUT)

# add try intterupt loop
try:
	while True:
		print("Ran")
		GPIO.output(PIN1, GPIO.HIGH)
		sleep(0.5)
		GPIO.output(PIN1, GPIO.LOW)
		sleep(0.5)

except KeyboardInterrupt:
	GPIO.cleanup()
