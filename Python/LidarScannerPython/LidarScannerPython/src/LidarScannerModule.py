import os
from math import cos, sin, pi, floor
import pygame
import time
from adafruit_rplidar import RPLidar, RPLidarException

SCREEN_WIDTH = 800 
SCREEN_HEIGHT = 800

def get_white_pixel_coords(data):
    points = []
    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2
    scale = (min(SCREEN_WIDTH, SCREEN_HEIGHT) // 2) * 0.9
    
    # We use a local max_distance or the global one
    current_max = max(data) if max(data) > 0 else 5000 

    for angle in range(360):
        distance = data[angle]
        if distance > 0:
            radians = angle * pi / 180.0
            x = distance * cos(radians)
            y = distance * sin(radians)
            
            screen_x = center_x + int(x / current_max * scale)
            screen_y = center_y + int(y / current_max * scale)
            
            if 0 <= screen_x < SCREEN_WIDTH and 0 <= screen_y < SCREEN_HEIGHT:
                points.append((screen_x, screen_y))
    return points

# This function turns a tuple into a lua readable string
def parse_snapshot_to_lua(tableString):
    # Example: [(200,402), (242, 432)
    # We convert these to luau readable.
    # Replace [], and () with { or }
    bracketMap = str.maketrans({
    "(": "{",
    ")": "}",
    "[": "{",
    "]": "}",
    })
    return tableString.translate(bracketMap)
