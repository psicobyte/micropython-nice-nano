/*
 * This file is part of the MicroPython project, http://micropython.org/
 *
 * The MIT License (MIT)
 *
 * Copyright (c) 2022 Arduino SA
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

#include "nrf.h"
#include "nrf_gpio.h"
#include "nrf_rtc.h"
#include "nrf_sdm.h"
#include "nrf_soc.h"

// nice!nano v2 / TENSTAR ProMicro NRF52840
#define PIN_VCC_CTRL                  (13)   // P0.13: high = external 3V3/VCC on
#define DFU_MAGIC_UF2_RESET           0x57

void NICE_NANO_board_early_init(void) {
    // Adafruit bootloader leaves RTC1 COMPARE0 irq enabled; disable it.
    nrf_rtc_event_disable(NRF_RTC1, NRF_RTC_INT_COMPARE0_MASK);
    nrf_rtc_int_disable(NRF_RTC1, NRF_RTC_INT_COMPARE0_MASK);

    // Enable both DC/DC converters (REG0: VDDH -> VDD, REG1: VDD -> core).
    // The board has the required inductors; this roughly halves the current
    // drawn by the CPU and radio compared with the default LDO mode.
    uint8_t sd_en = 0;
    (void)sd_softdevice_is_enabled(&sd_en);
    if (sd_en) {
        // POWER registers are owned by the SoftDevice while it is enabled.
        (void)sd_power_dcdc_mode_set(NRF_POWER_DCDC_ENABLE);
        (void)sd_power_dcdc0_mode_set(NRF_POWER_DCDC_ENABLE);
    } else {
        NRF_POWER->DCDCEN = 1;
        NRF_POWER->DCDCEN0 = 1;
    }

    // Turn on the switched VCC output pin.
    nrf_gpio_cfg_output(PIN_VCC_CTRL);
    nrf_gpio_pin_set(PIN_VCC_CTRL);
}

void NICE_NANO_board_enter_bootloader(void) {
    __disable_irq();
    NRF_POWER->GPREGRET = DFU_MAGIC_UF2_RESET;
    NVIC_SystemReset();
}
