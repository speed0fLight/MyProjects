import pigpio
import time

# GPIO pin to monitor
PIN = 4

pi = pigpio.pi()
if not pi.connected:
    exit()

# Set pin as input
pi.set_mode(PIN, pigpio.INPUT)

# Variables to store timing
start_tick = 0
last_duty = 0

def cbf(gpio, level, tick):
    global start_tick, last_duty
    if level == 1:  # Rising edge
        start_tick = tick
    elif level == 0:  # Falling edge
        end_tick = tick
        # Calculate time high in microseconds
        diff = pigpio.tickDiff(start_tick, end_tick)
        # Assuming 1000Hz (1000us period) for example
        # duty cycle = (time_high / period) * 100
        print(f"Time High: {diff} us")
        if diff > 1995 and diff < 2100:
            # The switch is active
            print("on")
        elif diff > 900 and diff < 1000:
            print("off")

# Attach callback to both edges
cb = pi.callback(PIN, pigpio.EITHER_EDGE, cbf)

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    cb.cancel()
    pi.stop()
