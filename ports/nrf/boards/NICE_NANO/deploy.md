This board definition targets the nice!nano v2 and its Pro Micro nRF52840
clones (such as the TENSTAR ProMicro NRF52840) that ship with the Adafruit
UF2 bootloader and SoftDevice S140 6.1.1. The application starts at
0x26000. It has been tested on a red TENSTAR board only.

1. Download the SoftDevice if needed:

   `./drivers/bluetooth/download_ble_stack.sh s140_nrf52_6_1_1`

2. Build the firmware in `ports/nrf`:

   `make BOARD=NICE_NANO uf2`

   The file `build-NICE_NANO-s140/firmware.uf2` is created.

3. Enter the bootloader: short RST to GND twice within 0.5 s, call
   `machine.bootloader()`, or open the USB serial port at 1200 baud and
   close it. A USB drive called `NICENANO` appears.

4. Copy `firmware.uf2` to that drive. The board writes it and restarts.

Warning: P0.14 and P0.16 are tied to the RESET net on this board. Never
drive them low.
