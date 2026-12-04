#!/usr/bin/env python3
"""
Second CAN node for M1's CAN bench test: the CANable on the Mac talks to m1_can_test.ino.

    python3 control/pcb/drive-core-m1/docs/m1_can_test/m1_can_peer.py

Prints every frame M1 sends (0x101, about two a second), sends 0x200 once a second with a
counter, and checks that M1 answers each one with 0x201 carrying the same bytes. Ctrl-C to
stop; it prints a tally. 500 kbit/s unless --bitrate says otherwise.

Finds the adapter the same way as scripts/sevcon_sniff.py (and takes the same --interface
and --channel). Needs:  pip install python-can pyserial
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "scripts"))
from sevcon_sniff import can, find_ports, guess_interface, open_bus  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="CAN peer for M1's bench test")
    ap.add_argument("--interface", help="slcan, seeedstudio, gs_usb, pcan (default: guess from the port)")
    ap.add_argument("--channel", help="serial port (default: first USB serial port found)")
    ap.add_argument("--bitrate", type=int, default=500_000)
    a = ap.parse_args()

    iface, channel = a.interface, a.channel
    if iface not in ("gs_usb", "pcan", "virtual") and not channel:
        ports, _ = find_ports()
        if not ports:
            sys.exit("No USB serial adapter found. Pass --channel, or --interface gs_usb for candleLight firmware.")
        # The Teensy is a usbmodem port too: skip it if the CANable is also there.
        channel = ports[0]
        if len(ports) > 1:
            print(f"Several ports found {ports}; using {channel}. If that is the Teensy, pass --channel.")
    iface = iface or guess_interface(channel)
    print(f"Adapter: {iface} on {channel}, {a.bitrate // 1000} kbit/s")
    bus = open_bus(iface, channel, a.bitrate, silent=False)

    sent = from_m1 = good_echo = bad_echo = 0
    pending = {}
    seq = 0
    next_send = time.time() + 1
    try:
        while True:
            now = time.time()
            if now >= next_send:
                next_send = now + 1
                data = bytes([seq & 0xFF, 0x50, 0x43, 0, 0, 0, 0, 0])   # counter, "PC"
                bus.send(can.Message(arbitration_id=0x200, data=data, is_extended_id=False))
                pending[data] = now
                sent += 1
                seq += 1
            m = bus.recv(timeout=0.05)
            if m is None or m.is_error_frame:
                continue
            d = bytes(m.data)
            if m.arbitration_id == 0x101:
                from_m1 += 1
                print(f"from M1  0x101 [{m.dlc}] {d.hex(' ')}")
            elif m.arbitration_id == 0x201:
                if d in pending:
                    ms = (time.time() - pending.pop(d)) * 1000
                    good_echo += 1
                    print(f"echo OK  0x201 [{m.dlc}] {d.hex(' ')}  ({ms:.0f} ms)")
                else:
                    bad_echo += 1
                    print(f"echo ??  0x201 [{m.dlc}] {d.hex(' ')}  (matches nothing sent)")
            else:
                print(f"other    0x{m.arbitration_id:03X} [{m.dlc}] {d.hex(' ')}")
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()
    print(f"\nSent 0x200: {sent}   echoes back: {good_echo}   wrong echoes: {bad_echo}   "
          f"frames from M1: {from_m1}")


if __name__ == "__main__":
    main()
