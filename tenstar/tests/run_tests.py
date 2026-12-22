#!/usr/bin/env python3
"""Run the TENSTAR nRF52840 test suite from the host PC.

1) Runs board_tests.py on the board (via raw-paste) and shows the result.
2) Runs USB/REPL tests that can only be done from the host:
   - Ctrl+C with the input buffer full (the bug that was fixed in the firmware)
   - Sending large scripts in raw-paste mode (like Thonny/mpremote)
   - USB output throughput
   - Recovery after a soft reboot and after a hardware reset

Usage:  python3 run_tests.py [/dev/ttyACM0] [--board-only] [--no-reset] [--bootloader [--uf2 PATH]]

--bootloader: also test entering the bootloader by opening the port at 1200 baud.
              To leave the bootloader the firmware is flashed again from the .uf2 file.
--uf2 PATH:   firmware used by --bootloader. Default: the build output of this
              repository (ports/nrf/build-NICE_NANO-s140/firmware.uf2).
Requires: pyserial  (pip install pyserial)
Close Thonny before running it (it holds the port).
"""
import os
import struct
import sys
import time

import serial

HERE = os.path.dirname(os.path.abspath(__file__))
_ARGS = sys.argv[1:]
PORT = next((a for i, a in enumerate(_ARGS)
             if not a.startswith("--") and (i == 0 or _ARGS[i - 1] != "--uf2")), "/dev/ttyACM0")
BOARD_ONLY = "--board-only" in sys.argv
NO_RESET = "--no-reset" in sys.argv
BOOTLOADER = "--bootloader" in sys.argv
_UF2_ARG = _ARGS[_ARGS.index("--uf2") + 1] if "--uf2" in _ARGS[:-1] else None
UF2 = os.path.abspath(_UF2_ARG or os.path.join(HERE, "..", "..", "ports", "nrf",
                                               "build-NICE_NANO-s140", "firmware.uf2"))


class Board:
    def __init__(self, port):
        self.port = port
        self.open()

    def open(self, wait=15):
        t0 = time.time()
        while True:
            try:
                self.s = serial.Serial(self.port, 115200, timeout=0.1, write_timeout=3)
                return
            except (serial.SerialException, OSError):
                if time.time() - t0 > wait:
                    raise
                time.sleep(0.3)

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass

    def read(self, t):
        b = b""
        t0 = time.time()
        while time.time() - t0 < t:
            b += self.s.read(4096)
        return b

    def read_until(self, end, t=10):
        b = b""
        t0 = time.time()
        while not b.endswith(end) and time.time() - t0 < t:
            c = self.s.read(1)
            if c:
                b += c
        return b

    def raw(self):
        self.s.write(b"\r\x03\x03")
        time.sleep(0.1)
        self.s.reset_input_buffer()
        self.s.write(b"\r\x01")
        r = self.read_until(b"raw REPL; CTRL-B to exit\r\n>", 3)
        if not r.endswith(b">"):
            raise RuntimeError("could not enter raw REPL: %r" % r[-60:])

    def normal(self):
        self.s.write(b"\x02")
        self.read(0.3)

    def send_raw_paste(self, code):
        self.s.write(b"\x05A\x01")
        conf = self.s.read(2)
        t0 = time.time()
        while len(conf) < 2 and time.time() - t0 < 2:
            conf += self.s.read(2 - len(conf))
        if conf != b"R\x01":
            raise RuntimeError("raw-paste not acknowledged: %r" % conf)
        window = struct.unpack("<H", self.s.read(2))[0]
        remaining = window
        i = 0
        while i < len(code):
            while remaining == 0 or self.s.in_waiting:
                d = self.s.read(1)
                if d == b"\x01":
                    remaining += window
                elif d == b"\x04":
                    self.s.write(b"\x04")
                    raise RuntimeError("the board aborted the transfer")
                elif d:
                    raise RuntimeError("unexpected byte %r" % d)
            chunk = code[i:i + remaining]
            self.s.write(chunk)
            i += len(chunk)
            remaining -= len(chunk)
        self.s.write(b"\x04")
        ack = self.read_until(b"\x04", 5)
        if not ack.endswith(b"\x04"):
            raise RuntimeError("no end-of-transfer acknowledgement: %r" % ack)

    def execute(self, code, timeout=30, live=False):
        """Execute code in the raw REPL. Returns (output, error)."""
        if isinstance(code, str):
            code = code.encode()
        self.send_raw_paste(code)
        output = b""
        t0 = time.time()
        while b"\x04" not in output and time.time() - t0 < timeout:
            c = self.s.read(256)
            if c:
                if live:
                    txt = c.split(b"\x04")[0].decode(errors="replace").replace("\r\n", "\n")
                    sys.stdout.write(txt)
                    sys.stdout.flush()
                output += c
        if b"\x04" not in output:
            raise TimeoutError("the board did not finish within %d s" % timeout)
        out, rest = output.split(b"\x04", 1)
        while not rest.endswith(b"\x04>") and time.time() - t0 < timeout + 5:
            c = self.s.read(256)
            if c:
                rest += c
            elif not rest.endswith(b"\x04>"):
                time.sleep(0.01)
        return out.decode(errors="replace"), rest[:-2].decode(errors="replace")


def usb_device_number():
    try:
        import subprocess
        out = subprocess.run(["lsusb"], capture_output=True, text=True).stdout
        for l in out.splitlines():
            if "f055:9802" in l:
                return l.split()[3]
    except Exception:
        pass
    return None


results = []


def record(name, ok, info):
    results.append((name, ok))
    print("[PC] %s %-40s %s" % ("OK   " if ok else "FAIL ", name, info))


# ------------------------------------------------------------------ host tests
def test_ctrl_c_with_full_buffer(p):
    prog = ("import time\nn=0\nwhile True:\n    n+=1\n    time.sleep_ms(50)\n")
    p.send_raw_paste(prog.encode())
    time.sleep(0.3)
    sent = 0
    try:
        for _ in range(100):
            p.s.write(b"z" * 32)
            sent += 32
    except serial.SerialTimeoutException:
        record("Ctrl+C with full input buffer", False,
               "USB blocked after %d bytes (unfixed firmware)" % sent)
        return False
    p.s.write(b"\x03")
    r = p.read_until(b"\x04>", 4)
    ok = b"KeyboardInterrupt" in r
    record("Ctrl+C with full input buffer", ok,
           "%d bytes sent to a program that does not read; Ctrl+C %s" % (sent, "works" if ok else "does NOT work"))
    return ok


def test_raw_paste(p, n=20):
    failures = 0
    max_size = 0
    for k in range(n):
        lines = 10 + (k * 37) % 120
        code = "s=0\n" + "".join("s+=%d  # %s\n" % (i, "x" * 50) for i in range(lines)) + "print(s)\n"
        max_size = max(max_size, len(code))
        out, err = p.execute(code, timeout=10)
        if out.strip() != str(sum(range(lines))) or err:
            failures += 1
    record("Large scripts via raw-paste", failures == 0,
           "%d transfers (up to %d bytes), %d failures" % (n, max_size, failures))


def test_throughput(p):
    code = "import sys\nb='x'*1023+'\\n'\nfor i in range(200):\n    sys.stdout.write(b)\n"
    t0 = time.time()
    out, err = p.execute(code, timeout=30)
    dt = time.time() - t0
    n = len(out)
    ok = n >= 200 * 1024 and not err
    record("USB output throughput", ok, "%d KB in %.2f s = %.0f KB/s" % (n // 1024, dt, n / 1024 / dt))


def test_soft_reboot(p):
    p.normal()
    oks = 0
    for _ in range(3):
        p.s.write(b"\x04")
        r = p.read_until(b">>> ", 5)
        p.s.write(b"print(6*7)\r")
        r2 = p.read_until(b">>> ", 3)
        if b"MicroPython" in r and b"42" in r2:
            oks += 1
    record("Recovery after soft reboot", oks == 3, "%d/3 successful reboots" % oks)
    p.raw()


def test_hardware_reset(p):
    before = usb_device_number()
    try:
        p.s.write(b"import machine; machine.reset()\r\x04")
    except Exception:
        pass
    p.close()
    time.sleep(1.5)
    t0 = time.time()
    while time.time() - t0 < 15:
        d = usb_device_number()
        if d and d != before and os.path.exists(PORT):
            break
        time.sleep(0.3)
    time.sleep(1.5)
    p.open()
    p.raw()
    out, _ = p.execute("import machine; print(machine.reset_cause())")
    ok = out.strip() != ""
    record("Hardware reset and reconnection", ok,
           "USB %s -> %s in %.1f s, reset_cause=%s" % (before, usb_device_number(), time.time() - t0, out.strip()))


def bootloader_drive():
    import subprocess
    out = subprocess.run(["lsblk", "-rno", "LABEL,MOUNTPOINT"], capture_output=True, text=True).stdout
    for l in out.splitlines():
        fields = l.split()
        if len(fields) == 2 and fields[0] == "NICENANO":
            return fields[1]
    return None


def test_bootloader_1200(p):
    import shutil
    if not os.path.isfile(UF2):
        record("Bootloader via 1200 baud", False,
               "firmware .uf2 not found (%s), pass --uf2 PATH; not tested" % UF2)
        return
    p.close()
    s = serial.Serial(PORT, 1200)
    time.sleep(0.2)
    s.close()
    t0 = time.time()
    m = None
    while time.time() - t0 < 15 and not m:
        m = bootloader_drive()
        time.sleep(0.5)
    if not m:
        record("Bootloader via 1200 baud", False, "the NICENANO drive did not appear (automount?)")
        p.open()
        return
    info = open(os.path.join(m, "INFO_UF2.TXT")).read().splitlines()[0]
    try:
        shutil.copy(UF2, m)
        os.sync()
    except OSError:
        pass  # the board resets on receiving the last block and the drive disappears
    t1 = time.time()
    while time.time() - t1 < 30 and not (usb_device_number() and os.path.exists(PORT)):
        time.sleep(0.5)
    time.sleep(2)
    p.open()
    p.raw()
    out, _ = p.execute("print(6*7)")
    record("Bootloader via 1200 baud", out.strip() == "42",
           "%s; reflashed %s and back in %.0f s" % (info[:20], os.path.basename(UF2), time.time() - t0))


# ------------------------------------------------------------------ main
def main():
    print("Connecting to %s ..." % PORT)
    p = Board(PORT)
    p.raw()

    print("\n### Tests on the board (board_tests.py)\n")
    with open(os.path.join(HERE, "board_tests.py"), "rb") as f:
        code = f.read()
    try:
        out, err = p.execute(code, timeout=120, live=True)
        if err:
            print("\n!!! Error on the board:\n" + err)
        board_ok = "FINAL_RESULT: ALL_OK" in out and not err
    except Exception as e:
        print("\n!!! %s" % e)
        board_ok = False

    if not BOARD_ONLY:
        print("\n### USB / REPL tests from the host\n")
        for fn in (test_ctrl_c_with_full_buffer, test_raw_paste, test_throughput, test_soft_reboot):
            try:
                p.raw()
                fn(p)
            except Exception as e:
                record(fn.__name__, False, "exception: %r" % e)
        if BOOTLOADER:
            try:
                test_bootloader_1200(p)
            except Exception as e:
                record("Bootloader via 1200 baud", False, "exception: %r" % e)
        if not NO_RESET:
            try:
                test_hardware_reset(p)
            except Exception as e:
                record("Hardware reset and reconnection", False, "exception: %r" % e)

    p.normal()
    p.close()
    pc_failures = sum(1 for _, ok in results if not ok)
    print("\n" + "=" * 60)
    print("Board: %s   |   PC: %d/%d passed" % ("ALL OK" if board_ok else "FAILURES",
                                               len(results) - pc_failures, len(results)))
    print("=" * 60)
    sys.exit(0 if board_ok and pc_failures == 0 else 1)


if __name__ == "__main__":
    main()
