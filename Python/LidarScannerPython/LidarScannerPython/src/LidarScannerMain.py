# This program will recieve electrical pulses as input from the flight controller.
# Also will control the LiDAR.

# PROGRAM STRUCTURE
# TOP (THIS SECTION): Pigpio setup for GPIO input via PWM (Flight controller pins)
# MIDDLE (Pygame display setup)
# BOTTOM (LiDAR controller and snapshot control)

import pigpio
import time

# GPIO pins to monitor
PRIMER_SWITCH_PIN = 17
SNAPSHOT_ACTIVATE_PIN = 4

pi = pigpio.pi()
if not pi.connected:
    exit()

# Set pin as input
pi.set_mode(PRIMER_SWITCH_PIN, pigpio.INPUT)
pi.set_mode(SNAPSHOT_ACTIVATE_PIN, pigpio.INPUT)

# Variables to store timing
start_tick = 0
last_duty = 0

# Logic
snapshot_active = False
primer_active = False

def primer_toggle(gpio, level, tick):
    global start_tick, last_duty, primer_active
    if level == 1:  # Rising edge
        start_tick = tick
    elif level == 0:  # Falling edge
        end_tick = tick
        
        # Calculate time high in microseconds
        diff = pigpio.tickDiff(start_tick, end_tick)

        if diff > 900 and diff < 1100:
            # The switch is active
            primer_active = True
            print("primer on")
        else:
            primer_active = False
            print("primer off")

# This functions checks if the snapshot button is being pressed.
def snapshot_button(gpio, level, tick):
    global start_tick, last_duty, snapshot_active
    if level == 1:  # Rising edge
        start_tick = tick
    elif level == 0:  # Falling edge
        if not primer_active:
            return
        end_tick = tick
        
        # Calculate time high in microseconds
        diff = pigpio.tickDiff(start_tick, end_tick)
        
        # (diff > 1900 and diff < 2100) = Is this button active?
        if (diff > 1900 and diff < 2100) and snapshot_active == False:
            snapshot_active = True
            # The switch is active
            takeSnapshot()
            print("\033[33mtaking snapshot\033[0m")
        elif (diff > 1900 and diff < 2100) == False and snapshot_active == True:
            snapshot_active = False

# Attach callback to both edges
primer_cb = pi.callback(PRIMER_SWITCH_PIN, pigpio.EITHER_EDGE, primer_toggle)
snapshot_cb = pi.callback(SNAPSHOT_ACTIVATE_PIN, pigpio.EITHER_EDGE, snapshot_button)

# End of input detection

# ----------------------- Beginning of LiDAR Controller + Pygame libs ------------------------------
import os
from LidarScannerModule import get_white_pixel_coords
from LidarScannerModule import parse_snapshot_to_lua
from math import cos, sin, pi, floor
import pygame
import random
import time
from adafruit_rplidar import RPLidar, RPLidarException

# --------------- Setting up pygame and the display ------------------
# pygame config
SCREEN_WIDTH = 800 
SCREEN_HEIGHT = 800
PORT_NAME = '/dev/ttyS0'

pygame.init()
lcd = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("RPLidar Scanner")
pygame.mouse.set_visible(True)
lcd.fill((0, 0, 0))
pygame.display.update()

# Setup the RPLidar
lidar = RPLidar(None, PORT_NAME, timeout=3)
max_distance = 0

def process_data(data):
    global max_distance
    lcd.fill((0, 0, 0))
 
    # Calculate the center of the screen
    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2
 
    # Scale factor: Use 90% of the smallest screen dimension
    scale = (min(SCREEN_WIDTH, SCREEN_HEIGHT) // 2) * 0.9
 
    for angle in range(360):
        distance = data[angle]
        if distance > 0:
            # We cap distance at 5000mm for scaling, but you can increase this
            max_distance = max([min([5000, distance]), max_distance])
 
            radians = angle * pi / 180.0
            x = distance * cos(radians)
            y = distance * sin(radians)
 
            # Map the math coordinates to our new screen size
            # We divide by max_distance to normalize, then multiply by our scale
            screen_x = center_x + int(x / max_distance * scale)
            screen_y = center_y + int(y / max_distance * scale)
 
            # Draw a slightly larger point (2x2) so it's easier to see on a big screen
            if 0 <= screen_x < SCREEN_WIDTH and 0 <= screen_y < SCREEN_HEIGHT:
                lcd.fill((255, 255, 255), (screen_x, screen_y, 2, 2))
 
    pygame.display.update()

scan_data = [0]*360

def init_lidar():
    try:
        print("Reseting lidar motor.")
        lidar.stop()
        lidar.stop_motor()
        time.sleep(1)
        lidar.clear_input()
        print(f"Connected to: {lidar.info}")
    except Exception as e:
        print(f"Setup error: {e}")

init_lidar()

# This number will be used for file saving.
session_id = random.randint(1, 999999)
snapshot_count = 1
# break snapshots into a different group
break_snap = False

# ---- snapshot function ----
def takeSnapshot():
    global snapshot_count, session_id
    DataString = str( get_white_pixel_coords(scan_data) )
    with open(f"../output/snapshot_id{session_id}_{snapshot_count}.txt", "w") as f:
        f.write( parse_snapshot_to_lua(DataString) )
        print(f"Saved snapshot to ../output/snapshot_id{session_id}_{snapshot_count}.txt")
        snapshot_count += 1
# ------------ Beginning of LiDAR Scanner loop ---------
try:
    while True:
        try:
            for scan in lidar.iter_scans():
                for (_, angle, distance) in scan:
                    scan_data[min([359, floor(angle)])] = distance
                    
                #print(scan_data) This prints the table with distance (in mm) on all the points 0-359
                process_data(scan_data)
                
                # Activate snapshot if "f" is pressed
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pass
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_f:
                            takeSnapshot()
            
        except RPLidarException as e:
            print(f"Resetting lidar: {e}")
            lidar.stop()
            lidar.clear_input()
            time.sleep(0.5)
except KeyboardInterrupt:
	print("Program ended")
finally:
	# Turn off input detection
    primer_cb.cancel()
    snapshot_cb.cancel()
    # pi.stop()
    # Turn off LiDAR
    lidar.stop()
    lidar.stop_motor()
    lidar.disconnect()
