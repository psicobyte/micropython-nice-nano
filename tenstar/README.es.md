# MicroPython para la TENSTAR ProMicro NRF52840 (compatible nice!nano v2)

*[Read in English](README.md)*

Firmware, notas y pruebas para usar MicroPython en la **TENSTAR ProMicro NRF52840**, un clon de la
[nice!nano v2](https://nicekeyboards.com/docs/nice-nano/). Este repositorio es un fork de
[MicroPython](https://github.com/micropython/micropython) v1.29.0 con una definición de placa nueva,
`NICE_NANO`, y algunas correcciones para el port nRF.

> **Hardware probado.** Todo esto se ha probado **solo en una TENSTAR roja**. No disponemos de una
> nice!nano original ni de una TENSTAR negra, así que en esas placas no está probado. Como la
> TENSTAR copia el diseño de la nice!nano v2, el firmware debería funcionar también en ella, pero
> no lo podemos confirmar. Lo que no se ha comprobado en la placa va marcado *(según documentación)*.

---

## Contenido

1. [Organización del repositorio](#1-organización-del-repositorio)
2. [La placa](#2-la-placa)
3. [Pinout](#3-pinout)
4. [MicroPython](#4-micropython)
5. [Batería de pruebas](#5-batería-de-pruebas)
6. [Solución de problemas](#6-solución-de-problemas)
7. [Enlaces](#7-enlaces)

---

## 1. Organización del repositorio

La rama `nice-nano` parte de la etiqueta `v1.29.0` de MicroPython. Encima hay commits pequeños e
independientes que siguen las normas de MicroPython, para que se puedan fusionar o proponer a
upstream uno a uno:

| Commit | Qué hace |
|---|---|
| `shared/tinyusb: Add option to always drain the CDC RX FIFO.` | Corrige el bloqueo del USB cuando un programa no lee la entrada (ver [Corrección del USB](#corrección-del-usb)). |
| `nrf/modules/machine: Run Timer and RTCounter callbacks protected.` | Una excepción en un callback ya no bloquea la placa. |
| `nrf/modules/machine/rtcounter: Reject RTC0 when the SoftDevice is used.` | `RTCounter(0)` da `ValueError` en vez de reiniciar el chip. |
| `nrf/modules/machine/temp: Return whole degrees without the SoftDevice.` | `Temp.read()` devuelve siempre grados. |
| `nrf/modules/machine/pin: Fix Pin.irq(None) not releasing the pin.` | El pin vuelve a funcionar como GPIO normal tras quitarle la IRQ. |
| `nrf/modules/machine/uart: Make the RX buffer size configurable.` | Añade `MICROPY_HW_UART_RX_BUF_SIZE`. |
| `nrf/modules/machine: Implement unique_id() and freq() on nRF52.` | |
| `nrf/boards/NICE_NANO: Add board definition for the nice!nano v2.` | La placa en sí: [`ports/nrf/boards/NICE_NANO`](../ports/nrf/boards/NICE_NANO). |
| `tenstar: Add documentation, tests and examples for the TENSTAR board.` | Esta carpeta y [`.github/README.md`](../.github/README.md). No está pensado para upstream. |

Contenido de esta carpeta:

```
tenstar/README.md            documentación en inglés
tenstar/README.es.md         este documento
tenstar/examples/            board_check.py (LED, temperatura, BLE…) y ble_uart.py (UART por BLE)
tenstar/tests/board_tests.py 26 pruebas que se ejecutan en la placa
tenstar/tests/run_tests.py   lanzador desde el PC y pruebas de USB
```

El firmware compilado (`.uf2`) no está en git: descárgalo de la página de
[releases](https://github.com/psicobyte/micropython-nice-nano/releases) o compílalo (ver [Compilar](#compilar-desde-las-fuentes)).

Los ejemplos y las pruebas están en inglés, igual que sus mensajes.

---

## 2. La placa

| Característica | Valor |
|---|---|
| Microcontrolador | Nordic **nRF52840** (QIAAC0): ARM Cortex-M4F a 64 MHz |
| Memoria | 1 MB de flash y 256 KB de RAM |
| Radio | Bluetooth 5 (BLE), Thread, Zigbee, ANT y 2,4 GHz propietario; antena en la placa |
| USB | USB-C nativo (USB 2.0 Full Speed) |
| Cristales | 32 MHz (radio y USB) y 32,768 kHz (RTC de bajo consumo) |
| Tamaño | 33 × 17,8 mm, huella Pro Micro (12 + 12 pines y 3 pines extra abajo) |
| Batería | LiPo de 3,7 V en B+ / B−, cargador integrado de 100 mA (300 mA con el puente BOOST) |
| Salida VCC | 3,3 V conmutable desde P0.13 |
| LED | **rojo** de usuario en P0.15 y **azul** de carga, que controla el cargador. Al revés que la nice!nano original (azul el de usuario, naranja el de carga): ver [Alimentación](#alimentación) |
| Programación | bootloader UF2 por USB y pads SWD (SWDIO/SWCLK) en la cara inferior |
| Precio y fuente | unos 11 € — <https://tenstar.pro/nrf52840-pro-micro-board/> |

### Bootloader que trae

Leído de `INFO_UF2.TXT` en la unidad USB del bootloader:

```
UF2 Bootloader 0.6.0 lib/nrfx (v2.0.0) lib/tinyusb (0.10.1-41-gdf0cda2d)
Model: nice!nano
Board-ID: nRF52840-nicenano
SoftDevice: S140 version 6.1.1
Date: Jun 19 2021
```

Es el bootloader UF2 de Adafruit para la nice!nano. El mapa de memoria de la flash es este:

| Dirección | Contenido |
|---|---|
| `0x00000` – `0x00FFF` | MBR |
| `0x01000` – `0x25FFF` | SoftDevice S140 6.1.1 (pila Bluetooth de Nordic) |
| `0x26000` – … | **aplicación** (MicroPython) |
| `0xB4000` – `0xF3FFF` | sistema de archivos de MicroPython (256 KB, LittleFS) |
| `0xF4000` – `0xFFFFF` | bootloader UF2 |

**Cómo entrar en el bootloader:**
- une **RST con GND dos veces en menos de 0,5 s**, o
- ejecuta `machine.bootloader()` desde MicroPython, o
- abre el puerto serie USB a 1200 baudios y ciérralo.

Aparece una unidad USB llamada **`NICENANO`**. Copia en ella un archivo `.uf2` y la placa se graba y
se reinicia sola.

---

## 3. Pinout

El diagrama de pines del fabricante está en la [página del producto](https://tenstar.pro/nrf52840-pro-micro-board/).

Vista desde arriba, con el USB arriba. Cada pin muestra su número en la serigrafía, el pin del chip y
su nombre Arduino:

| Izquierda | Chip | Arduino | | Derecha | Chip | Arduino |
|---|---|---|---|---|---|---|
| B− | batería − (GND) | — | | B+ | batería + | — |
| 006 | P0.06 | D1 (TX) | | RAW | batería + | — |
| 008 | P0.08 | D0 (RX) | | GND | — | — |
| GND | — | — | | RST | P0.18 / RESET | — |
| GND | — | — | | VCC | 3,3 V conmutable | — |
| 017 | P0.17 | D2 | | 031 | P0.31 (AIN7) | D21 |
| 020 | P0.20 | D3 | | 029 | P0.29 (AIN5) | D20 |
| 022 | P0.22 | D4 | | 002 | P0.02 (AIN0) | D19 |
| 024 | P0.24 | D5 | | 115 | P1.15 | D18 |
| 100 | P1.00 | D6 | | 113 | P1.13 | D15 |
| 011 | P0.11 | D7 | | 111 | P1.11 | D14 |
| 104 | P1.04 | D8 | | 010 | P0.10 (NFC2) | D16 |
| 106 | P1.06 | D9 | | 009 | P0.09 (NFC1) | D10 |

Pines extra en el borde inferior: **101 (P1.01), 102 (P1.02) y 107 (P1.07)**. Pads de la cara inferior:
VDD, DIO (SWDIO), CLK (SWCLK) y GND.

**Numeración en MicroPython:** P0.xx es `Pin(xx)` y P1.xx es `Pin(32 + xx)`. Por ejemplo, P1.13 es
`Pin(45)`. También valen los nombres: `Pin("D15")`, `Pin("P1_13")`.

**Frecuencia de los pines** *(según el fabricante y Nordic)*: el diagrama del fabricante distingue
los pines de *High Frequency* y de *Low Frequency*. Nordic recomienda no usar los de baja
frecuencia, que están cerca de la radio, para señales de más de unos 10 kHz mientras la radio está
activa.

### Pines con función especial (¡importante!)

Datos del [esquema oficial de la nice!nano v2](https://nicekeyboards.com/docs/nice-nano/pinout-schematic),
confirmados con las pruebas:

| Pin | Qué es | Notas |
|---|---|---|
| **P0.14** | **unido a la red RESET** | Lee siempre 1. **Si lo pones como salida a 0, reinicias la placa.** No usar. |
| **P0.16** | **unido a la red RESET** | Igual que P0.14. **No usar.** |
| P0.18 | nRESET (pin RST) | Ponerle pull-down reinicia la placa. |
| P0.13 | control de VCC | Activa el regulador XC6220 que alimenta el pin VCC. El firmware lo pone a 1 al arrancar para que VCC esté encendido. A 0 se apaga VCC (útil para ahorrar con tiras LED, etc.). |
| P0.15 | LED rojo (usuario) | Activo en alto, con resistencia de 1 kΩ. |
| P0.00 / P0.01 | cristal de 32,768 kHz | No están accesibles. |
| P0.04 | **libre** (AIN2) | No llega a los pines Pro Micro. La v2 **no** tiene divisor de batería aquí (la v1 sí). |
| P0.09 / P0.10 | NFC1 / NFC2 | En esta placa funcionan como GPIO normales (comprobado). |

### Alimentación

Datos del esquema de la nice!nano v2, que el clon copia:

- **USB (VBUS) → cargador BQ24075 → VDDH** del nRF52840. El regulador interno del chip genera los
  3,3 V (VDD). El TENSTAR usa un cargador equivalente (marcado "LTH7R").
- La **batería** (B+) entra por el mismo cargador. Se puede medir **VDDH** con el ADC interno
  (canal VDDHDIV5): con USB da unos **4,7 V**. En el firmware: `nicenano.vddh()`.
- **Convertidores DC/DC:** la placa lleva las bobinas, y el firmware activa los dos (REG0 y REG1)
  al arrancar. Según Nordic, reduce de forma notable el consumo de la CPU y la radio frente al modo
  LDO por defecto. Comprobado que la placa es estable con ellos; el ahorro no se ha medido.
- El **LED azul** lo controla el cargador (pin /CHG) y no está conectado a ningún GPIO (comprobado:
  con USB, ningún pin accesible está forzado desde fuera; leen igual que al aire con pull-up y con
  pull-down).
- **Colores al revés que la nice!nano.** En la nice!nano original el LED de usuario (P0.15) es azul y
  el de carga naranja. En la TENSTAR es al contrario: el de **P0.15 es rojo** y el de **carga es azul**
  (comprobado en la placa). Es un cambio conocido en muchos clones: lo recogen la
  [wiki de nrfmicro](https://github.com/joric/nrfmicro/wiki/ALternatives) (también para las TENSTAR negras),
  [done.land](https://done.land/components/microcontroller/families/nordic/nrf52840/developmentboards/promicroclone/gpio/)
  y [revspace](https://revspace.nl/NRF52840). Como el color varía entre lotes, si dudas, haz parpadear
  P0.15: el LED que responde es el de usuario.
- **Qué indica el LED azul de carga:**

  | Situación | LED azul |
  |---|---|
  | USB sin batería | parpadeo rápido y tenue (comprobado) |
  | USB con batería cargándose | encendido fijo *(según documentación)* |
  | USB con batería ya cargada | apagado *(según documentación)* |
  | Solo batería, sin USB | apagado *(según documentación)* |

  El parpadeo sin batería es normal: el cargador busca una batería, la tensión de B+ sube enseguida
  porque no hay nada conectado, corta la carga y vuelve a empezar. En cada ciclo enciende un momento
  el LED, y por eso se ve tenue.
- **Puente BOOST** (cara inferior): sube la corriente de carga de 100 a 300 mA. Úsalo solo con baterías
  de más de 500 mAh.
- Consumo en reposo *(según el fabricante)*: unos 20 µA.

---

## 4. MicroPython

### Por qué un firmware a medida

MicroPython **no tiene un firmware oficial** para la nice!nano. El más parecido, el de la
Seeed XIAO nRF52840, está enlazado para el SoftDevice **7.3.0** con la aplicación en `0x27000`.
Esta placa trae el SoftDevice **6.1.1** y arranca la aplicación en `0x26000`, así que ese firmware
no funciona aquí.

Por eso existe la definición de placa `NICE_NANO`, en [`ports/nrf/boards/NICE_NANO`](../ports/nrf/boards/NICE_NANO):
- SoftDevice S140 6.1.1 (Bluetooth activo) y aplicación en `0x26000`.
- 256 KB de sistema de archivos LittleFS en `/flash`.
- REPL por USB CDC, LED en P0.15, VCC activado al arrancar y `machine.bootloader()` hacia el UF2.
- UART en P0.06 (TX) y P0.08 (RX); SPI0 con SCK P1.13, MOSI P0.10 y MISO P1.11.

### Mejoras respecto a MicroPython estándar

Hechas tras comparar con CircuitPython (que sí tiene placa `nice_nano`) y con lo que sacaron las
pruebas. Cada una tiene su commit y su prueba en la batería.

| Mejora | Detalle |
|---|---|
| Convertidores DC/DC activados al arrancar | Menor consumo (REG0 y REG1). |
| Excepciones en callbacks de `Timer` y `RTCounter` | Antes dejaban la CPU colgada en modo interrupción. Ahora se muestra `Uncaught exception in IRQ callback handler` y se para ese timer. |
| Callbacks | Aceptan cualquier objeto invocable (métodos, closures), no solo funciones. |
| `RTCounter(0)` | Da `ValueError` en vez de reiniciar la placa (RTC0 es del SoftDevice). `Timer(0)` ya lo hacía. |
| `Temp.read()` | Devuelve siempre grados enteros (antes, centésimas con el Bluetooth apagado). |
| `machine.unique_id()` y `machine.freq()` | Devuelven el ID de 8 bytes del chip y 64000000. |
| `Pin.irq(handler=None)` | Ahora libera el pin de verdad. Antes el canal GPIOTE seguía controlándolo y el pin no servía como salida. |
| UART | Búfer de recepción de 255 bytes (antes 63). |
| Nombres de pines | `Pin("LED")`, `"VCC_ON"`, `"TX"`, `"RX"`, `"SDA"` (P0.17), `"SCL"` (P0.20), `"SCK"`, `"MOSI"`, `"MISO"`, `"NFC1"`, `"NFC2"`, `"AIN0/2/5/7"`, además de `"D0"`…`"D21"` y `"P0_xx"`/`"P1_xx"`. |
| Módulo `nicenano` | `vddh()` (voltios de batería), `usb_connected()`, `vcc(True/False)` (salida VCC) y `led(True/False)`. |
| Bootloader por 1200 baudios | Abrir el puerto a 1200 baudios y cerrarlo entra en el bootloader UF2, como en Arduino. |

### Corrección del USB

La versión estándar de MicroPython tiene un fallo en `shared/tinyusb/mp_usbd_cdc.c`.

**Síntoma:** si un programa en ejecución no lee la entrada estándar y el PC le envía más de unos
700 bytes, el USB se bloquea del todo. Aparece *Write timeout*, Ctrl+C deja de funcionar y Thonny
muestra *"Could not interrupt current process"*.

**Causa:** cuando el búfer de entrada (512 bytes) se llena, el firmware deja de vaciar la cola del
USB, y el Ctrl+C se queda atascado detrás.

**Solución:** vaciar siempre la cola, detectar el Ctrl+C y descartar el resto si no cabe. Se activa
con `MICROPY_HW_USB_CDC_DRAIN_WHEN_FULL`.

### Instalar o actualizar

1. Descarga `firmware.uf2` de la página de [releases](https://github.com/psicobyte/micropython-nice-nano/releases), o compílalo.
2. Entra en el bootloader: une RST con GND dos veces, ejecuta `machine.bootloader()` o abre el
   puerto a 1200 baudios y ciérralo.
3. Copia el `.uf2` a la unidad `NICENANO`.
4. La placa se reinicia y aparece como `/dev/ttyACM0`, con el USB ID `f055:9802` ("MicroPython Board").

### Compilar desde las fuentes

Hace falta el [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads)
(probado con la 14.2.rel1, `arm-none-eabi`) en el `PATH`:

```bash
git clone --branch nice-nano https://github.com/psicobyte/micropython-nice-nano.git
cd micropython-nice-nano
make -C mpy-cross
cd ports/nrf
make BOARD=NICE_NANO submodules
./drivers/bluetooth/download_ble_stack.sh s140_nrf52_6_1_1
make BOARD=NICE_NANO -j8 uf2        # -> build-NICE_NANO-s140/firmware.uf2
```

### Usarlo

**Thonny:** en *Herramientas → Opciones → Intérprete*, elige **"MicroPython (genérico)"** con el
puerto `/dev/ttyACM0`. Con este firmware funciona con la configuración normal.

**mpremote:**
```bash
pipx install mpremote
mpremote connect /dev/ttyACM0                 # consola (REPL)
mpremote connect /dev/ttyACM0 run tenstar/examples/board_check.py
mpremote connect /dev/ttyACM0 cp programa.py :main.py   # arranque automático
```

Ejemplo básico:
```python
from machine import Pin, Temp
import nicenano
led = Pin("LED", Pin.OUT); led.on()    # LED rojo
print(Temp.read())                     # temperatura del chip, en grados
print(nicenano.vddh())                 # tensión de batería (o ~4,7 V con USB)
nicenano.vcc(False)                    # apaga la salida VCC de 3,3 V
```

Bluetooth, con el módulo `ubluepy`, no con el `bluetooth` estándar:
```python
from ubluepy import Peripheral, Scanner
Peripheral().advertise(device_name="MiPlaca")     # visible en nRF Connect
for e in Scanner().scan(2000):                    # escanear 2 s
    print(e.addr(), e.rssi())
```
Ejemplo completo (UART BLE para el móvil, LED y temperatura): [`examples/ble_uart.py`](examples/ble_uart.py).
Sus órdenes son `on`, `off`, `temp` y `hello`; cualquier otro texto se devuelve como eco.
Cuidado con el manejador de `setConnectionHandler`: se ejecuta en una interrupción y si se le escapa
una excepción la placa se bloquea del todo (hay que desenchufarla). Este `ubluepy` no tiene
`Characteristic.getHandle()`.

### Peculiaridades del firmware (comprobadas)

| Tema | Detalle |
|---|---|
| Sistema de archivos | Está en **`/flash`**, no en `/`. Tiene unos 240 KB libres. La escritura es lenta (≈ 8 KB/s) y la lectura rápida. |
| `Timer(0)` y `RTCounter(0)` | Los usa el SoftDevice y dan `ValueError`. Están libres `Timer(1..4)` y `RTCounter(2)`. `RTCounter(1)` lo usa `time`. |
| Callbacks de `Timer` y `RTCounter` | Se ejecutan **dentro de la interrupción**, con la memoria bloqueada: no pueden crear objetos (listas, cadenas, floats…). Si fallan, se muestra el aviso sin texto de error (`ValueError: `) y el timer se para. |
| `RTCounter` | Cuenta a 8 Hz (125 ms por tick). |
| UART | El búfer de recepción es de 255 bytes. `UART(0, …)` ignora los pines y usa siempre P0.06/P0.08. No tiene `deinit()`. **No la desactives a mano** (registro ENABLE=0): el driver se bloquea. |
| SPI | Los pines de `SPI(0, sck=…, mosi=…, miso=…)` solo se aplican **la primera vez** tras un reset. Si se vuelve a crear con otros pines, se ignoran y siguen los anteriores (hay que hacer `machine.reset()`). Sin pines, usa SCK P1.13, MOSI P0.10 y MISO P1.11. |
| `PWM` | La firma es `PWM(Pin(n), freq=…, duty_u16=…)`, sin id. |
| `machine.reset_cause()` | `PWRON_RESET`=16, `HARD_RESET`=0 (pin reset), `WDT_RESET`=1, `SOFT_RESET`=2, `LOCKUP_RESET`=3. |
| Rendimiento | Un bucle Python de 20 000 iteraciones tarda unos 250 ms. El USB envía unos 345 KB/s. |
| Memoria | Unos 200 KB de heap libres. Se puede reservar un bloque de 64 KB, pero no siempre uno de 100 KB, por fragmentación. |

---

## 5. Batería de pruebas

En [`tests/`](tests). Comprueba la placa **sin conectar nada a los pines**, solo con el USB.

```bash
cd tenstar/tests
python3 run_tests.py                # placa + pruebas de USB desde el PC (~25 s, reinicia la placa al final)
python3 run_tests.py --board-only   # solo las 26 pruebas en la placa
python3 run_tests.py --no-reset     # todo menos el reset final
python3 run_tests.py --bootloader   # además entra al bootloader por 1200 baudios y regraba el .uf2
```

Necesita `pyserial`, este firmware y que **Thonny esté cerrado**. `--bootloader` regraba el
firmware compilado en `ports/nrf/build-NICE_NANO-s140/`, o el archivo que indiques con `--uf2 RUTA`.
`board_tests.py` también se puede ejecutar directamente desde Thonny.

### Cómo se prueba sin cables

- **GPIO:** se activan los pull-up y pull-down internos y se lee el registro IN; las salidas se
  leen a través del propio buffer de entrada.
- **IRQ de pin:** los flancos se generan cambiando el pull del pin.
- **ADC:** cada entrada analógica se fuerza a 3,3 V o a 0 V con los pull internos.
- **PWM:** se muestrea el propio pin y se calcula el ciclo de trabajo.
- **UART y SPI:** bucle interno, redirigiendo RX/MISO al mismo pin que TX/MOSI con los registros PSEL.
- **VDDH:** se lee directamente con el canal VDDHDIV5 del SAADC.

### Resultado de referencia

Ver el bloque de salida en la [versión en inglés](README.md#reference-result): las 26 pruebas en la
placa y las 6 desde el PC pasan en una TENSTAR roja, con el firmware compilado de esta rama y
`run_tests.py --bootloader` (22 de diciembre de 2026; la primera pasada, con el mismo código, fue el
23 de noviembre de 2026).
Se ha comprobado con tres pasadas seguidas, para asegurar que una pasada no deja la placa en mal
estado para la siguiente. La prueba 21 muestra dos avisos `Uncaught exception`: son esperados.

---

## 6. Solución de problemas

| Síntoma | Causa probable y solución |
|---|---|
| Thonny: *Write timeout* o *Could not interrupt* | Firmware sin la corrección del USB: instala este. Si no, desenchufa y vuelve a enchufar. |
| La placa aparece en USB pero no responde | Desenchufa y vuelve a enchufar. Si pasa a menudo, comprueba que usas este firmware. |
| La placa se reinicia sola al ejecutar algo | ¿Pull-down en P0.18 o salida a 0 en P0.14/P0.16? |
| Pin IRQ, Timer o PWM dejan de funcionar | Con el firmware estándar: una excepción dentro de un callback de interrupción. Haz `machine.reset()` y actualiza. |
| `Bluetooth … status: 0x08` | El anuncio ya está activo. Es normal si lo vuelves a activar sin reiniciar. |
| No aparece la unidad `NICENANO` | Haz el doble toque RST-GND más rápido (menos de 0,5 s), o usa `machine.bootloader()`. |
| `mpremote` o el script de pruebas no conectan | Thonny ocupa el puerto: ciérralo. |

---

## 7. Enlaces

- Producto TENSTAR: <https://tenstar.pro/nrf52840-pro-micro-board/>
- Documentación de la nice!nano: <https://nicekeyboards.com/docs/nice-nano/>
- Pinout y esquema de la nice!nano: <https://nicekeyboards.com/docs/nice-nano/pinout-schematic>
- Bootloader UF2 de Adafruit (placa nice_nano): <https://github.com/adafruit/Adafruit_nRF52_Bootloader/tree/master/src/boards/nice_nano>
- MicroPython, port nRF: <https://github.com/micropython/micropython/tree/master/ports/nrf>
- MicroPython para la XIAO nRF52840 (referencia): <https://micropython.org/download/SEEED_XIAO_NRF52/>
- CircuitPython para la nice!nano (alternativa con firmware oficial): <https://circuitpython.org/board/nice_nano/>
- Placa `promicro_nrf52840` en Zephyr: <https://docs.zephyrproject.org/latest/boards/others/promicro_nrf52840/doc/index.html>
- Definición de la nice!nano en ZMK: <https://github.com/zmkfirmware/zmk/tree/main/app/boards/nicekeyboards/nice_nano>
- Pinout de la familia nrfmicro y nice!nano: <https://github.com/joric/nrfmicro/wiki/Pinout>
- Clones del nRF52840 Pro Micro (incluida la TENSTAR; LEDs cambiados): <https://github.com/joric/nrfmicro/wiki/ALternatives>
- Notas sobre el clon TENSTAR en done.land: <https://done.land/components/microcontroller/families/nordic/nrf52840/developmentboards/promicroclone/>
- Especificación del nRF52840: <https://docs.nordicsemi.com/bundle/ps_nrf52840/page/keyfeatures_html5.html>

## Licencia

MicroPython y la definición de la placa están bajo licencia MIT (ver [`LICENSE`](../LICENSE)).
El contenido de esta carpeta `tenstar/` está bajo la misma licencia.
