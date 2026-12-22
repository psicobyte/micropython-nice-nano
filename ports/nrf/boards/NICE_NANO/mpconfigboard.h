/*
 * This file is part of the MicroPython project, http://micropython.org/
 *
 * The MIT License (MIT)
 *
 * Copyright (c) 2016 Glenn Ruben Bakke
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 */

#define MICROPY_HW_BOARD_NAME       "nice!nano v2 (TENSTAR ProMicro NRF52840)"
#define MICROPY_HW_MCU_NAME         "NRF52840"

#define MICROPY_BOARD_EARLY_INIT        NICE_NANO_board_early_init
#define MICROPY_BOARD_ENTER_BOOTLOADER(nargs, args) NICE_NANO_board_enter_bootloader()

#define MICROPY_HW_ENABLE_USBDEV    (1)
// Keep USB CDC alive and Ctrl-C working when a program does not read stdin
#define MICROPY_HW_USB_CDC_DRAIN_WHEN_FULL (1)
// Opening the port at 1200 baud and closing it enters the UF2 bootloader
#define MICROPY_HW_USB_CDC_1200BPS_TOUCH (1)
// UART receive buffer (default is 64 -> 63 usable bytes)
#define MICROPY_HW_UART_RX_BUF_SIZE (256)
#define MICROPY_HW_USB_CDC          (1)
#define MICROPY_PY_MACHINE_UART     (1)
#define MICROPY_PY_MACHINE_HW_PWM   (1)
#define MICROPY_PY_MACHINE_RTCOUNTER (1)
#define MICROPY_PY_MACHINE_I2C      (1)
#define MICROPY_PY_MACHINE_ADC      (1)
#define MICROPY_PY_MACHINE_TEMP     (1)
#define MICROPY_HW_HAS_FLASH        (1)

#define MICROPY_HW_ENABLE_RNG       (1)

#define MICROPY_HW_HAS_LED          (1)
#define MICROPY_HW_LED_COUNT        (1)
#define MICROPY_HW_LED_PULLUP       (0)
#define MICROPY_HW_LED1             (15) // P0.15 user LED (red on TENSTAR, blue on nice!nano), active high
// NOTE: P0.14 and P0.16 are tied to the RESET net on the nice!nano v2 PCB.
// Never drive them low.

// UART config (Pro Micro D1/D0)
#define MICROPY_HW_UART1_TX         (6)  // P0.06
#define MICROPY_HW_UART1_RX         (8)  // P0.08

// SPI0 config
#define MICROPY_HW_SPI0_NAME        "SPI0"
#define MICROPY_HW_SPI0_SCK         (32 + 13) // P1.13
#define MICROPY_HW_SPI0_MOSI        (10)      // P0.10
#define MICROPY_HW_SPI0_MISO        (32 + 11) // P1.11

#define MICROPY_HW_PWM0_NAME        "PWM0"
#define MICROPY_HW_PWM1_NAME        "PWM1"
#define MICROPY_HW_PWM2_NAME        "PWM2"

#define HELP_TEXT_BOARD_LED         "1"

void NICE_NANO_board_early_init(void);
void NICE_NANO_board_enter_bootloader(void);
