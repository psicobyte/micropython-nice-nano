# Quick check of the TENSTAR ProMicro NRF52840 (nice!nano v2) with MicroPython.
# Run it with:  mpremote connect /dev/ttyACM0 run board_check.py

import time
import os
from machine import Pin, Temp

print("Board:", os.uname().machine)


# 1) User LED on P0.15 (active high; red on the TENSTAR, blue on a nice!nano)
led = Pin("LED", Pin.OUT)
print("Blinking the LED...")
for _ in range(5):
    led.on()
    time.sleep_ms(200)
    led.off()
    time.sleep_ms(200)

# 2) Internal chip temperature
print("Chip temperature: %d C" % Temp.read())

# 3) Power: VDDH is the battery (or ~4.7 V from the charger on USB)
import nicenano

print("VDDH: %.2f V, USB: %s" % (nicenano.vddh(), nicenano.usb_connected()))

# 4) Internal filesystem
print("Files:", os.listdir("/flash"))
st = os.statvfs("/flash")
print("Free space: %d KB" % (st[0] * st[3] // 1024))

# 5) Bluetooth: advertise as "TenstarNano" (look for it with nRF Connect on a phone)
try:
    from ubluepy import Peripheral

    p = Peripheral()
    p.advertise(device_name="TenstarNano")
    print("Bluetooth: advertising as 'TenstarNano'")
except Exception as e:
    print("Bluetooth not available:", e)

# 6) Loop: the LED toggles once a second and the temperature is printed
print("Loop running (Ctrl+C to stop)")
while True:
    led.value(not led.value())
    print("T=%d C" % Temp.read())
    time.sleep(1)
