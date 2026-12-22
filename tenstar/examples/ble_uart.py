# Bluetooth LE example for the TENSTAR ProMicro NRF52840 with MicroPython.
#
# The board advertises as "TENSTAR" and offers the Nordic UART Service (NUS),
# which many apps understand: nRF Connect, nRF Toolbox (UART), Serial Bluetooth
# Terminal, Bluefruit Connect...
#
# How to try it:
#   1. Run this script from Thonny (F5) or copy it to the board as main.py.
#   2. On the phone, open nRF Connect, look for "TENSTAR" and tap CONNECT.
#      The user LED (red on the TENSTAR) is on while connected.
#   3. In the "Nordic UART Service":
#        - TX (6E400003...): tap the arrows icon to enable notifications.
#          The temperature and supply voltage arrive every 5 s.
#        - RX (6E400002...): write text (UTF-8) to send commands:
#            on / off   switch the LED on or off
#            temp       ask for the temperature now
#            hello      the board answers with a greeting
#            anything else is echoed back
#
# Important: this firmware uses ubluepy, not the standard `bluetooth` module.
# The event handler runs in interrupt context, so it only stores data; the
# real work is done in the main loop.

import time
from machine import Pin, Temp
from ubluepy import Service, Characteristic, UUID, Peripheral, constants

try:
    import nicenano  # module from the NICE_NANO firmware (VDDH voltage)
except ImportError:
    nicenano = None

NAME = "TENSTAR"
PERIOD_MS = 5000

led = Pin(15, Pin.OUT, value=0)

# --- Nordic UART Service ------------------------------------------------------
# Note: create each 128-bit UUID from its string; do not copy 128-bit UUID
# objects with UUID(other_uuid), because ubluepy loses the base in the copy.
uart = Service(UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E"))

rx = Characteristic(
    UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
    props=Characteristic.PROP_WRITE | Characteristic.PROP_WRITE_WO_RESP,
)
tx = Characteristic(
    UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
    props=Characteristic.PROP_NOTIFY,
    attrs=Characteristic.ATTR_CCCD,
)
uart.addCharacteristic(rx)
uart.addCharacteristic(tx)

# --- State shared with the event handler --------------------------------------
connected = False
notifications = False
received = []  # pending commands (bytes)
changes = []  # status messages to print outside the IRQ


cccd_handle = None  # handle of the TX CCCD, learnt on first use


def events(event, handle, data):
    # Runs inside an interrupt: an exception escaping from here leaves the CPU
    # stuck (no USB, no Ctrl-C), so everything is caught.
    global connected, notifications, cccd_handle
    try:
        if event == constants.EVT_GAP_CONNECTED:
            connected = True
            changes.append("connected")
        elif event == constants.EVT_GAP_DISCONNECTED:
            connected = False
            notifications = False
            changes.append("disconnected")
        elif event == constants.EVT_GATTS_WRITE:
            # This ubluepy has no Characteristic.getHandle(). A write to the
            # CCCD is 2 bytes: 01 00 (enable) or 00 00 (disable).
            # Everything else goes to RX.
            is_cccd = handle == cccd_handle or (
                cccd_handle is None and len(data) == 2 and data[1] == 0 and data[0] <= 3
            )
            if is_cccd:
                cccd_handle = handle
                notifications = bool(data[0] & 1)
                changes.append("notifications ON" if notifications else "notifications OFF")
            else:
                received.append(bytes(data))  # copy: `data` is temporary
    except Exception:
        changes.append("error in the event handler")


peripheral = Peripheral()
peripheral.addService(uart)
peripheral.setConnectionHandler(events)


def advertise():
    peripheral.advertise(device_name=NAME, services=[uart])


def send(text):
    """Send text through TX in 20-byte chunks (default MTU)."""
    if not (connected and notifications):
        return
    data = text.encode()
    try:
        for i in range(0, len(data), 20):
            tx.write(data[i : i + 20])
    except OSError as e:  # e.g. the phone has just disconnected
        print("could not send:", e)


def measurement():
    t = Temp.read()
    if nicenano:
        return "T=%d C V=%.2f V\n" % (t, nicenano.vddh())
    return "T=%d C\n" % t


def handle_command(command):
    text = command.decode().strip()
    print("received:", repr(text))
    c = text.lower()
    if c == "on":
        led.value(1)
        send("LED on\n")
    elif c == "off":
        led.value(0)
        send("LED off\n")
    elif c == "temp":
        send(measurement())
    elif c == "hello":
        send("Hello from the TENSTAR!\n")
    else:
        send("echo: " + text + "\n")


# --- Main loop -----------------------------------------------------------------
advertise()
print("Advertising as", NAME, "- connect with nRF Connect. Ctrl-C to stop.")

last = time.ticks_ms()
was_connected = False
try:
    while True:
        while changes:
            print("BLE:", changes.pop(0))
        if connected != was_connected:
            was_connected = connected
            led.value(1 if connected else 0)
            if not connected:
                advertise()  # become visible again after disconnecting
        while received:
            handle_command(received.pop(0))
        if time.ticks_diff(time.ticks_ms(), last) >= PERIOD_MS:
            last = time.ticks_ms()
            send(measurement())
        time.sleep_ms(50)
except KeyboardInterrupt:
    pass
finally:
    if connected:
        peripheral.disconnect()
    else:
        peripheral.advertise_stop()
    led.value(0)
    print("Bluetooth stopped")
