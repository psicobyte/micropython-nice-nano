# MicroPython for the TENSTAR ProMicro NRF52840 (nice!nano v2 compatible)

*[Leer en español](README.es.md)*

Firmware, notes and tests to run MicroPython on the **TENSTAR ProMicro NRF52840**, a clone of the
[nice!nano v2](https://nicekeyboards.com/docs/nice-nano/). This repository is a fork of
[MicroPython](https://github.com/micropython/micropython) v1.29.0 with a new board definition,
`NICE_NANO`, and a few fixes for the nRF port.

> **Tested hardware.** Everything here has been tested on a **red TENSTAR** board only. We do not
> have a genuine nice!nano, nor a black TENSTAR, so on those boards it is untested. Since the
> TENSTAR copies the nice!nano v2 design, the firmware should work on it too, but we cannot
> confirm it. Statements not checked on the board are marked *(per documentation)*.

---

## Contents

1. [Repository layout](#1-repository-layout)
2. [The board](#2-the-board)
3. [Pinout](#3-pinout)
4. [MicroPython](#4-micropython)
5. [Test suite](#5-test-suite)
6. [Troubleshooting](#6-troubleshooting)
7. [Links](#7-links)

---

## 1. Repository layout

The `nice-nano` branch starts at the MicroPython `v1.29.0` tag. On top of it there are small,
self-contained commits that follow MicroPython's conventions, so they could be merged or proposed
upstream one by one:

| Commit | What it does |
|---|---|
| `shared/tinyusb: Add option to always drain the CDC RX FIFO.` | Fixes the USB hang when a program does not read stdin (see [USB fix](#usb-fix)). |
| `nrf/modules/machine: Run Timer and RTCounter callbacks protected.` | An exception in a callback no longer locks up the board. |
| `nrf/modules/machine/rtcounter: Reject RTC0 when the SoftDevice is used.` | `RTCounter(0)` raises `ValueError` instead of resetting the chip. |
| `nrf/modules/machine/temp: Return whole degrees without the SoftDevice.` | `Temp.read()` always returns degrees. |
| `nrf/modules/machine/pin: Fix Pin.irq(None) not releasing the pin.` | The pin works again as a plain GPIO after removing its IRQ. |
| `nrf/modules/machine/uart: Make the RX buffer size configurable.` | Adds `MICROPY_HW_UART_RX_BUF_SIZE`. |
| `nrf/modules/machine: Implement unique_id() and freq() on nRF52.` | |
| `nrf/boards/NICE_NANO: Add board definition for the nice!nano v2.` | The board itself: [`ports/nrf/boards/NICE_NANO`](../ports/nrf/boards/NICE_NANO). |
| `tenstar: Add documentation, tests and examples for the TENSTAR board.` | This folder, plus [`.github/README.md`](../.github/README.md). Not meant for upstream. |

Contents of this folder:

```
tenstar/README.md            this document
tenstar/README.es.md         Spanish translation
tenstar/examples/            board_check.py (LED, temperature, BLE...) and ble_uart.py (BLE UART)
tenstar/tests/board_tests.py 26 tests that run on the board
tenstar/tests/run_tests.py   host-side runner, plus USB tests
```

The compiled firmware (`.uf2`) is not stored in git: download it from the
[releases](https://github.com/psicobyte/micropython-nice-nano/releases) page or build it (see [Building](#building-from-source)).

---

## 2. The board

| Feature | Value |
|---|---|
| Microcontroller | Nordic **nRF52840** (QIAAC0): ARM Cortex-M4F at 64 MHz |
| Memory | 1 MB flash and 256 KB RAM |
| Radio | Bluetooth 5 (BLE), Thread, Zigbee, ANT and proprietary 2.4 GHz; on-board antenna |
| USB | Native USB-C (USB 2.0 Full Speed) |
| Crystals | 32 MHz (radio and USB) and 32.768 kHz (low-power RTC) |
| Size | 33 × 17.8 mm, Pro Micro footprint (12 + 12 pins and 3 extra pins at the bottom edge) |
| Battery | 3.7 V LiPo on B+ / B−, built-in 100 mA charger (300 mA with the BOOST jumper) |
| VCC output | Switchable 3.3 V, controlled by P0.13 |
| LEDs | **red** user LED on P0.15 and **blue** charge LED, driven by the charger. This is the reverse of the genuine nice!nano (blue user LED, orange charge LED): see [Power](#power) |
| Programming | UF2 bootloader over USB, and SWD pads (SWDIO/SWCLK) on the bottom side |
| Price and source | about 11 € — <https://tenstar.pro/nrf52840-pro-micro-board/> |

### Bootloader it ships with

Read from `INFO_UF2.TXT` on the bootloader's USB drive:

```
UF2 Bootloader 0.6.0 lib/nrfx (v2.0.0) lib/tinyusb (0.10.1-41-gdf0cda2d)
Model: nice!nano
Board-ID: nRF52840-nicenano
SoftDevice: S140 version 6.1.1
Date: Jun 19 2021
```

It is Adafruit's UF2 bootloader for the nice!nano. The flash memory map is:

| Address | Contents |
|---|---|
| `0x00000` – `0x00FFF` | MBR |
| `0x01000` – `0x25FFF` | SoftDevice S140 6.1.1 (Nordic's Bluetooth stack) |
| `0x26000` – … | **application** (MicroPython) |
| `0xB4000` – `0xF3FFF` | MicroPython filesystem (256 KB, LittleFS) |
| `0xF4000` – `0xFFFFF` | UF2 bootloader |

**How to enter the bootloader:**
- short **RST to GND twice within 0.5 s**, or
- run `machine.bootloader()` from MicroPython, or
- open the USB serial port at 1200 baud and close it.

A USB drive called **`NICENANO`** appears. Copy a `.uf2` file to it and the board flashes it and
restarts by itself.

---

## 3. Pinout

The manufacturer's pinout diagram is on the [product page](https://tenstar.pro/nrf52840-pro-micro-board/).

Top view, with the USB connector at the top. Each pin shows its silkscreen number, the chip pin and
its Arduino name:

| Left | Chip | Arduino | | Right | Chip | Arduino |
|---|---|---|---|---|---|---|
| B− | battery − (GND) | — | | B+ | battery + | — |
| 006 | P0.06 | D1 (TX) | | RAW | battery + | — |
| 008 | P0.08 | D0 (RX) | | GND | — | — |
| GND | — | — | | RST | P0.18 / RESET | — |
| GND | — | — | | VCC | switchable 3.3 V | — |
| 017 | P0.17 | D2 | | 031 | P0.31 (AIN7) | D21 |
| 020 | P0.20 | D3 | | 029 | P0.29 (AIN5) | D20 |
| 022 | P0.22 | D4 | | 002 | P0.02 (AIN0) | D19 |
| 024 | P0.24 | D5 | | 115 | P1.15 | D18 |
| 100 | P1.00 | D6 | | 113 | P1.13 | D15 |
| 011 | P0.11 | D7 | | 111 | P1.11 | D14 |
| 104 | P1.04 | D8 | | 010 | P0.10 (NFC2) | D16 |
| 106 | P1.06 | D9 | | 009 | P0.09 (NFC1) | D10 |

Extra pins on the bottom edge: **101 (P1.01), 102 (P1.02) and 107 (P1.07)**. Pads on the bottom
side: VDD, DIO (SWDIO), CLK (SWCLK) and GND.

**Numbering in MicroPython:** P0.xx is `Pin(xx)` and P1.xx is `Pin(32 + xx)`. For example, P1.13 is
`Pin(45)`. Names also work: `Pin("D15")`, `Pin("P1_13")`.

**Pin frequency** *(per the manufacturer and Nordic)*: the manufacturer's diagram marks
*High Frequency* and *Low Frequency* pins. Nordic recommends not using the low-frequency pins,
which are close to the radio, for signals above about 10 kHz while the radio is active.

### Pins with a special role (important!)

From the [official nice!nano v2 schematic](https://nicekeyboards.com/docs/nice-nano/pinout-schematic),
confirmed by the tests:

| Pin | What it is | Notes |
|---|---|---|
| **P0.14** | **tied to the RESET net** | Always reads 1. **Driving it low resets the board.** Do not use. |
| **P0.16** | **tied to the RESET net** | Same as P0.14. **Do not use.** |
| P0.18 | nRESET (RST pin) | Enabling its pull-down resets the board. |
| P0.13 | VCC control | Enables the XC6220 regulator that feeds the VCC pin. The firmware sets it to 1 at start-up so VCC is on. Setting it to 0 turns VCC off (useful to save power with LED strips, etc.). |
| P0.15 | red user LED | Active high, with a 1 kΩ resistor. |
| P0.00 / P0.01 | 32.768 kHz crystal | Not accessible. |
| P0.04 | **free** (AIN2) | Not routed to the Pro Micro pins. The v2 has **no** battery divider here (the v1 did). |
| P0.09 / P0.10 | NFC1 / NFC2 | Work as normal GPIOs on this board (checked). |

### Power

From the nice!nano v2 schematic, which the clone copies:

- **USB (VBUS) → BQ24075 charger → VDDH** of the nRF52840. The chip's internal regulator makes the
  3.3 V (VDD). The TENSTAR uses an equivalent charger (marked "LTH7R").
- The **battery** (B+) goes through the same charger. **VDDH** can be measured with the internal
  ADC (VDDHDIV5 channel): on USB it reads about **4.7 V**. In the firmware: `nicenano.vddh()`.
- **DC/DC converters:** the board has the inductors, and the firmware enables both (REG0 and REG1)
  at start-up. Per Nordic, this noticeably lowers the CPU and radio current compared with the
  default LDO mode. The board is stable with them (checked); the saving has not been measured.
- The **blue LED** is driven by the charger (/CHG pin) and is not connected to any GPIO (checked: on
  USB, no accessible pin is driven externally; all read the same as floating pins with pull-up and
  with pull-down).
- **LED colours are swapped compared with the nice!nano.** On the genuine nice!nano the user LED
  (P0.15) is blue and the charge LED is orange. On the TENSTAR it is the other way round: the
  **P0.15 LED is red** and the **charge LED is blue** (checked on the board). This is a known change
  on many clones: it is reported by the
  [nrfmicro wiki](https://github.com/joric/nrfmicro/wiki/ALternatives) (also for black TENSTAR
  boards), [done.land](https://done.land/components/microcontroller/families/nordic/nrf52840/developmentboards/promicroclone/gpio/)
  and [revspace](https://revspace.nl/NRF52840). As colours vary between batches, if in doubt blink
  P0.15: the LED that responds is the user LED.
- **What the blue charge LED shows:**

  | Situation | Blue LED |
  |---|---|
  | USB, no battery | fast, dim blinking (checked) |
  | USB, battery charging | steady on *(per documentation)* |
  | USB, battery fully charged | off *(per documentation)* |
  | Battery only, no USB | off *(per documentation)* |

  Blinking without a battery is normal: the charger looks for a battery, the B+ voltage rises at
  once because nothing is connected, it stops charging and starts again. It lights the LED briefly
  on every cycle, which is why it looks dim.
- **BOOST jumper** (bottom side): raises the charge current from 100 to 300 mA. Only use it with
  batteries above 500 mAh.
- Idle current *(per the manufacturer)*: about 20 µA.

---

## 4. MicroPython

### Why a custom firmware

MicroPython has **no official firmware** for the nice!nano. The closest one, for the
Seeed XIAO nRF52840, is linked for SoftDevice **7.3.0** with the application at `0x27000`.
This board ships with SoftDevice **6.1.1** and starts the application at `0x26000`, so that
firmware does not run here.

Hence the `NICE_NANO` board definition in [`ports/nrf/boards/NICE_NANO`](../ports/nrf/boards/NICE_NANO):
- SoftDevice S140 6.1.1 (Bluetooth enabled) and application at `0x26000`.
- 256 KB LittleFS filesystem at `/flash`.
- REPL over USB CDC, LED on P0.15, VCC on at start-up and `machine.bootloader()` to the UF2
  bootloader.
- UART on P0.06 (TX) and P0.08 (RX); SPI0 with SCK P1.13, MOSI P0.10 and MISO P1.11.

### Improvements over stock MicroPython

Made after comparing with CircuitPython (which does have a `nice_nano` board) and from what the
tests found. Each one has its own commit and its own test in the suite.

| Improvement | Details |
|---|---|
| DC/DC converters enabled at start-up | Lower current (REG0 and REG1). |
| Exceptions in `Timer` and `RTCounter` callbacks | They used to leave the CPU stuck in interrupt mode. Now `Uncaught exception in IRQ callback handler` is printed and that timer is stopped. |
| Callbacks | Accept any callable object (methods, closures), not only functions. |
| `RTCounter(0)` | Raises `ValueError` instead of resetting the board (RTC0 belongs to the SoftDevice). `Timer(0)` already did. |
| `Temp.read()` | Always returns whole degrees (before, hundredths with Bluetooth off). |
| `machine.unique_id()` and `machine.freq()` | Return the chip's 8-byte ID and 64000000. |
| `Pin.irq(handler=None)` | Now really releases the pin. Before, the GPIOTE channel kept control of it and the pin did not work as an output. |
| UART | 255-byte receive buffer (63 before). |
| Pin names | `Pin("LED")`, `"VCC_ON"`, `"TX"`, `"RX"`, `"SDA"` (P0.17), `"SCL"` (P0.20), `"SCK"`, `"MOSI"`, `"MISO"`, `"NFC1"`, `"NFC2"`, `"AIN0/2/5/7"`, as well as `"D0"`…`"D21"` and `"P0_xx"`/`"P1_xx"`. |
| `nicenano` module | `vddh()` (battery volts), `usb_connected()`, `vcc(True/False)` (VCC output) and `led(True/False)`. |
| 1200 baud bootloader | Opening the port at 1200 baud and closing it enters the UF2 bootloader, as on Arduino. |

### USB fix

Stock MicroPython has a bug in `shared/tinyusb/mp_usbd_cdc.c`.

**Symptom:** if a running program does not read standard input and the PC sends it more than about
700 bytes, USB locks up completely. *Write timeout* appears, Ctrl+C stops working and Thonny shows
*"Could not interrupt current process"*.

**Cause:** when the input buffer (512 bytes) is full, the firmware stops draining the USB queue,
and the Ctrl+C is stuck behind it.

**Fix:** always drain the queue, detect Ctrl+C and drop the rest if it does not fit. It is enabled
with `MICROPY_HW_USB_CDC_DRAIN_WHEN_FULL`.

### Installing or updating

1. Download `firmware.uf2` from the [releases](https://github.com/psicobyte/micropython-nice-nano/releases) page, or build it.
2. Enter the bootloader: short RST to GND twice, run `machine.bootloader()`, or open the port at
   1200 baud and close it.
3. Copy the `.uf2` to the `NICENANO` drive.
4. The board restarts and shows up as `/dev/ttyACM0`, with USB ID `f055:9802` ("MicroPython Board").

### Building from source

You need the [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads)
(tested with 14.2.rel1, `arm-none-eabi`) in your `PATH`. From the root of this repository:

```bash
git clone --branch nice-nano https://github.com/psicobyte/micropython-nice-nano.git
cd micropython-nice-nano
make -C mpy-cross
cd ports/nrf
make BOARD=NICE_NANO submodules
./drivers/bluetooth/download_ble_stack.sh s140_nrf52_6_1_1
make BOARD=NICE_NANO -j8 uf2        # -> build-NICE_NANO-s140/firmware.uf2
```

### Using it

**Thonny:** in *Tools → Options → Interpreter*, choose **"MicroPython (generic)"** with port
`/dev/ttyACM0`. With this firmware it works with the default settings.

**mpremote:**
```bash
pipx install mpremote
mpremote connect /dev/ttyACM0                 # console (REPL)
mpremote connect /dev/ttyACM0 run tenstar/examples/board_check.py
mpremote connect /dev/ttyACM0 cp program.py :main.py   # run at start-up
```

Basic example:
```python
from machine import Pin, Temp
import nicenano
led = Pin("LED", Pin.OUT); led.on()    # red LED
print(Temp.read())                     # chip temperature, in degrees
print(nicenano.vddh())                 # battery voltage (or ~4.7 V on USB)
nicenano.vcc(False)                    # turn the 3.3 V VCC output off
```

Bluetooth uses the `ubluepy` module, not the standard `bluetooth`:
```python
from ubluepy import Peripheral, Scanner
Peripheral().advertise(device_name="MyBoard")     # visible in nRF Connect
for e in Scanner().scan(2000):                    # scan for 2 s
    print(e.addr(), e.rssi())
```
Full example (BLE UART for a phone, LED and temperature): [`examples/ble_uart.py`](examples/ble_uart.py).
Beware of the `setConnectionHandler` handler: it runs in an interrupt, and if an exception escapes
from it the board locks up completely (you have to unplug it). This `ubluepy` has no
`Characteristic.getHandle()`.

### Firmware quirks (checked)

| Topic | Details |
|---|---|
| Filesystem | It is at **`/flash`**, not `/`. About 240 KB free. Writing is slow (≈ 8 KB/s), reading is fast. |
| `Timer(0)` and `RTCounter(0)` | Used by the SoftDevice; they raise `ValueError`. `Timer(1..4)` and `RTCounter(2)` are free. `RTCounter(1)` is used by `time`. |
| `Timer` and `RTCounter` callbacks | Run **inside the interrupt**, with the heap locked: they cannot create objects (lists, strings, floats…). If they fail, the warning is printed without the error text (`ValueError: `) and the timer stops. |
| `RTCounter` | Counts at 8 Hz (125 ms per tick). |
| UART | The receive buffer is 255 bytes. `UART(0, …)` ignores the pins and always uses P0.06/P0.08. It has no `deinit()`. **Do not disable it by hand** (ENABLE=0 register): the driver locks up. |
| SPI | The pins given to `SPI(0, sck=…, mosi=…, miso=…)` are only applied **the first time** after a reset. If it is created again with other pins, they are ignored and the old ones stay (a `machine.reset()` is needed). Without pins, it uses SCK P1.13, MOSI P0.10 and MISO P1.11. |
| `PWM` | The signature is `PWM(Pin(n), freq=…, duty_u16=…)`, with no id. |
| `machine.reset_cause()` | `PWRON_RESET`=16, `HARD_RESET`=0 (pin reset), `WDT_RESET`=1, `SOFT_RESET`=2, `LOCKUP_RESET`=3. |
| Performance | A 20 000-iteration Python loop takes about 250 ms. USB sends about 345 KB/s. |
| Memory | About 200 KB of free heap. A 64 KB block can be allocated, but not always a 100 KB one, due to fragmentation. |

---

## 5. Test suite

In [`tests/`](tests). It checks the board **without connecting anything to the pins**, only USB.

```bash
cd tenstar/tests
python3 run_tests.py                # board + host-side USB tests (~25 s, resets the board at the end)
python3 run_tests.py --board-only   # only the 26 on-board tests
python3 run_tests.py --no-reset     # everything except the final reset
python3 run_tests.py --bootloader   # also enters the bootloader at 1200 baud and reflashes the .uf2
```

It needs `pyserial`, this firmware, and **Thonny must be closed**. `--bootloader` reflashes the
firmware built in `ports/nrf/build-NICE_NANO-s140/`, or the file given with `--uf2 PATH`.
`board_tests.py` can also be run directly from Thonny.

### How to test without wires

- **GPIO:** the internal pull-up and pull-down are enabled and the IN register is read; outputs
  are read back through the pin's own input buffer.
- **Pin IRQ:** edges are generated by changing the pin's pull.
- **ADC:** each analog input is forced to 3.3 V or 0 V with the internal pulls.
- **PWM:** the pin itself is sampled and the duty cycle is computed.
- **UART and SPI:** internal loopback, routing RX/MISO to the same pin as TX/MOSI with the PSEL
  registers.
- **VDDH:** read directly with the SAADC's VDDHDIV5 channel.

### Reference result

Checked on a red TENSTAR board on 22 December 2026, with the firmware built from this branch and
`run_tests.py --bootloader` (summary of the output; first run on 23 November 2026 with the same
code):

```
[ 1] OK    CPU not in an interrupt
[ 2] OK    System information                     MicroPython 1.29.0, 64 MHz
[ 3] OK    DC/DC converters enabled
[ 4] OK    Pin names and nicenano module
[ 5] OK    RAM (heap)                             ~200 KB free, 64 KB block OK
[ 6] OK    Arithmetic and floating point
[ 7] OK    Timing (ticks and sleep)               sleep_ms(200)=200 ms
[ 8] OK    Internal temperature sensor            ~21 °C
[ 9] OK    Power supply (VDD and VDDH)            VDD 100 %, VDDH 4.7 V (USB)
[10] OK    Random number generator
[11] OK    Hash and CRC                           SHA-256, CRC32
[12] OK    Filesystem (/flash)                    240 KB free
[13] OK    User LED (P0.15, red on TENSTAR)
[14] OK    P0.14 and P0.16 tied to RESET
[15] OK    GPIO: pull-up / pull-down (41 pins)
[16] OK    GPIO: output and readback (41 pins)
[17] OK    Pin interrupts (IRQ)                   10/10 edges; the pin is released when the IRQ is removed
[18] OK    ADC (8 analog inputs)
[19] OK    PWM (25 / 50 / 75 %)                   measured 24/49/75 %
[20] OK    Timers 1-4 (callbacks)                 ~20 ticks of 10 ms in 200 ms
[21] OK    Callbacks: errors and reserved resources  exception handled, Timer(0)/RTCounter(0) rejected
[22] OK    RTCounter 2 (callbacks)                8 ticks in 1.06 s
[23] OK    UART (internal loopback TX→RX)         20 + 250 bytes at 115200
[24] OK    SPI (internal loopback MOSI→MISO)      64 bytes at 125 kHz, 1 MHz and 8 MHz
[25] OK    I2C (empty bus)                        scan without devices
[26] OK    Bluetooth LE (enable, advertise, scan)
SUMMARY: 26 passed, 0 failed

[PC] OK    Ctrl+C with full input buffer          3200 bytes, Ctrl+C works
[PC] OK    Large scripts via raw-paste            20 sends of up to 7 KB
[PC] OK    USB output throughput                  ~350 KB/s
[PC] OK    Recovery after soft reboot             3/3
[PC] OK    Bootloader via 1200 baud               enters, reflashes and is back in ~8 s
[PC] OK    Hardware reset and reconnection        ~1.7 s
```

The suite was run three times in a row, to make sure one run does not leave the board in a bad
state for the next. Test 21 prints two `Uncaught exception` warnings: they are expected.

---

## 6. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| Thonny: *Write timeout* or *Could not interrupt* | Firmware without the USB fix: install this one. Otherwise, unplug and plug it back in. |
| The board shows up on USB but does not respond | Unplug and plug it back in. If it happens often, check that you are using this firmware. |
| The board resets by itself when running something | Pull-down on P0.18, or P0.14/P0.16 driven low? |
| Pin IRQ, Timer or PWM stop working | With stock firmware: an exception inside an interrupt callback. Run `machine.reset()` and update. |
| `Bluetooth … status: 0x08` | Advertising is already active. Normal if you enable it again without restarting. |
| The `NICENANO` drive does not appear | Double-tap RST-GND faster (within 0.5 s), or use `machine.bootloader()`. |
| `mpremote` or the test script cannot connect | Thonny is using the port: close it. |

---

## 7. Links

- TENSTAR product: <https://tenstar.pro/nrf52840-pro-micro-board/>
- nice!nano documentation: <https://nicekeyboards.com/docs/nice-nano/>
- nice!nano pinout and schematic: <https://nicekeyboards.com/docs/nice-nano/pinout-schematic>
- Adafruit UF2 bootloader (nice_nano board): <https://github.com/adafruit/Adafruit_nRF52_Bootloader/tree/master/src/boards/nice_nano>
- MicroPython, nRF port: <https://github.com/micropython/micropython/tree/master/ports/nrf>
- MicroPython for the XIAO nRF52840 (reference): <https://micropython.org/download/SEEED_XIAO_NRF52/>
- CircuitPython for the nice!nano (alternative with official firmware): <https://circuitpython.org/board/nice_nano/>
- `promicro_nrf52840` board in Zephyr: <https://docs.zephyrproject.org/latest/boards/others/promicro_nrf52840/doc/index.html>
- nice!nano definition in ZMK: <https://github.com/zmkfirmware/zmk/tree/main/app/boards/nicekeyboards/nice_nano>
- nrfmicro and nice!nano family pinout: <https://github.com/joric/nrfmicro/wiki/Pinout>
- nRF52840 Pro Micro clones (TENSTAR included; swapped LEDs): <https://github.com/joric/nrfmicro/wiki/ALternatives>
- Notes on the TENSTAR clone at done.land: <https://done.land/components/microcontroller/families/nordic/nrf52840/developmentboards/promicroclone/>
- nRF52840 product specification: <https://docs.nordicsemi.com/bundle/ps_nrf52840/page/keyfeatures_html5.html>

## License

MicroPython and the board definition are under the MIT license (see [`LICENSE`](../LICENSE)).
The contents of this `tenstar/` folder are under the same license.
