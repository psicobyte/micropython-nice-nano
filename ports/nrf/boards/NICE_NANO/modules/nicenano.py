# Helpers for the nice!nano v2 / TENSTAR ProMicro NRF52840 board.
#
#   import nicenano
#   nicenano.vddh()           -> supply voltage at VDDH in volts (battery or USB)
#   nicenano.usb_connected()  -> True if USB power (VBUS) is present
#   nicenano.vcc(False)       -> switch the external 3.3 V (VCC pin) off / on
#   nicenano.led(True)        -> user LED (P0.15, red on TENSTAR) on / off
#
# Warning: P0.14 and P0.16 are wired to RESET on this board. Never drive them low.

import time
from machine import Pin, mem32

_SAADC = 0x40007000
_led = None
_vcc = None


def led(on=None):
    """Set the user LED (P0.15, red on TENSTAR). With no argument, return its state."""
    global _led
    if _led is None:
        _led = Pin(15, Pin.OUT)
    if on is None:
        return (mem32[0x50000504] >> 15) & 1
    _led.value(1 if on else 0)


def vcc(on=None):
    """Switch the external VCC output (P0.13). With no argument, return its state."""
    global _vcc
    if on is None:
        return (mem32[0x50000504] >> 13) & 1
    if _vcc is None:
        _vcc = Pin(13, Pin.OUT, value=1 if on else 0)
    _vcc.value(1 if on else 0)


def usb_connected():
    """True if USB power (VBUS) is detected."""
    return bool(mem32[0x40000438] & 1)


def vddh():
    """Voltage at VDDH in volts: the battery (or ~4.7 V from the charger on USB)."""
    import array
    import uctypes

    B = _SAADC
    buf = array.array("h", [0, 0])
    ch = B + 0x510 + 7 * 16
    saved = (mem32[B + 0x500], mem32[B + 0x5F0], mem32[ch], mem32[ch + 4], mem32[ch + 8])
    try:
        mem32[B + 0x500] = 0
        mem32[ch] = 0x0D  # PSELP = VDDHDIV5
        mem32[ch + 4] = 0
        mem32[ch + 8] = 2 << 16  # gain 1/6, internal 0.6 V reference, 10 us
        mem32[B + 0x5F0] = 2  # 12 bit
        mem32[B + 0x62C] = uctypes.addressof(buf)
        mem32[B + 0x630] = 1
        mem32[B + 0x500] = 1
        mem32[B + 0x100] = 0
        mem32[B + 0x104] = 0
        mem32[B + 0x000] = 1  # START
        t = time.ticks_ms()
        while not mem32[B + 0x100] and time.ticks_diff(time.ticks_ms(), t) < 50:
            pass
        mem32[B + 0x004] = 1  # SAMPLE
        while not mem32[B + 0x104] and time.ticks_diff(time.ticks_ms(), t) < 100:
            pass
        mem32[B + 0x008] = 1  # STOP
    finally:
        mem32[ch], mem32[ch + 4], mem32[ch + 8] = saved[2], saved[3], saved[4]
        mem32[B + 0x5F0] = saved[1]
        mem32[B + 0x500] = saved[0]
    return max(buf[0], 0) / 4096 * 3.6 * 5
