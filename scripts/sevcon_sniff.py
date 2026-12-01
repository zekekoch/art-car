#!/usr/bin/env python3
"""
Sevcon Gen4 CAN sniffer and fault reader.

  python3 sevcon_sniff.py                 # find the adapter, find the bitrate, listen
  python3 sevcon_sniff.py --read-faults   # ...and ask the Gen4 for its active fault list

Finds a USB-CAN adapter, works out the bus bitrate in listen-only mode (so a wrong
guess can't disturb the bus), then listens and decodes CANopen traffic: heartbeats
(node ID and state) and EMCY fault messages. Everything is logged to a CSV in the
current folder. Ctrl-C to stop.

--read-faults uses CANopen SDO to read the Gen4's active-fault list (object 0x5300)
and each fault's text (object 0x5610). It writes only the two selector entries
those objects use to pick a fault; it changes no configuration.

Needs:  pip install python-can pyserial
Adapters: slcan (CANable and clones, /dev/cu.usbmodem*), Waveshare/Seeed-style
USB-CAN-A (CH340, /dev/cu.usbserial* or /dev/cu.wchusbserial*), gs_usb/candleLight
(pip install pyusb; brew install libusb), PCAN-USB (needs the PCBUSB library on macOS).
"""
import argparse
import csv
import datetime
import glob
import sys
import time

try:
    import can
except ImportError:
    sys.exit("python-can is not installed. Run:  pip install python-can pyserial")

RATES = [500_000, 250_000, 125_000, 1_000_000]
NMT_STATE = {0x00: "boot-up", 0x04: "stopped", 0x05: "operational", 0x7F: "pre-operational"}
SDO_ABORTS = {
    0x05040000: "SDO timeout",
    0x06010000: "unsupported access to object",
    0x06010001: "attempt to read a write-only object",
    0x06010002: "attempt to write a read-only object",
    0x06020000: "object does not exist",
    0x06040043: "general parameter incompatibility",
    0x06070010: "data type does not match",
    0x06070012: "data type too long",
    0x06070013: "data type too short",
    0x06090011: "sub-index does not exist",
    0x06090030: "value out of range",
    0x08000000: "general error",
    0x08000020: "cannot store or transfer (device state)",
    0x08000021: "cannot transfer (local control)",
    0x08000022: "cannot transfer (device state)",
}
SIZE_MISMATCH = {0x06070010, 0x06070012, 0x06070013}


# ---------------------------------------------------------------- adapter

ARDUINO_VIDS = {0x2341, 0x2A03}   # Arduino LLC, Arduino SRL: never a CAN adapter
CANABLE_VID = 0xAD50              # CANable slcan firmware


def find_ports():
    """Serial ports that could be a CAN adapter, CANables first. Returns (ports, skipped)."""
    pats = ["/dev/cu.usbmodem*", "/dev/cu.usbserial*", "/dev/cu.wchusbserial*",
            "/dev/ttyACM*", "/dev/ttyUSB*"]
    ports = sorted(p for pat in pats for p in glob.glob(pat))
    try:
        from serial.tools import list_ports
        vids = {p.device: p.vid for p in list_ports.comports()}
    except ImportError:
        vids = {}
    skipped = [p for p in ports if vids.get(p) in ARDUINO_VIDS]
    ports = [p for p in ports if p not in skipped]
    ports.sort(key=lambda p: vids.get(p) != CANABLE_VID)
    return ports, skipped


def guess_interface(port):
    if "usbmodem" in port or "ttyACM" in port:
        return "slcan"            # CANable / slcan firmware
    return "seeedstudio"          # CH340 USB-CAN-A style


def open_bus(iface, channel, bitrate, silent):
    if iface == "slcan":
        return can.Bus(interface="slcan", channel=channel, bitrate=bitrate, listen_only=silent)
    if iface == "seeedstudio":
        return can.Bus(interface="seeedstudio", channel=channel, bitrate=bitrate,
                       operation_mode="silent" if silent else "normal")
    if iface == "virtual":
        return can.Bus(interface="virtual", channel=channel)
    if iface == "gs_usb":
        return can.Bus(interface="gs_usb", channel=channel or 0, index=0, bitrate=bitrate)
    if iface == "pcan":
        return can.Bus(interface="pcan", channel=channel or "PCAN_USBBUS1", bitrate=bitrate)
    return can.Bus(interface=iface, channel=channel, bitrate=bitrate)


def scan_bitrate(iface, channel, secs):
    print("Scanning bitrates in listen-only mode (the controller must be keyed on)...")
    for rate in RATES:
        try:
            bus = open_bus(iface, channel, rate, silent=True)
        except Exception as e:
            print(f"  {rate // 1000:>4} kbit/s: could not open adapter ({e})")
            continue
        good, t0 = 0, time.time()
        try:
            while time.time() - t0 < secs:
                m = bus.recv(0.2)
                if m is not None and not m.is_error_frame:
                    good += 1
        finally:
            bus.shutdown()
        print(f"  {rate // 1000:>4} kbit/s: {good} frames")
        if good >= 2:
            return rate
    return None


# ---------------------------------------------------------------- decoding

def describe(msg):
    cid, d = msg.arbitration_id, bytes(msg.data)
    if cid == 0x000:
        return "NMT command"
    if cid == 0x080:
        return "SYNC"
    if 0x081 <= cid <= 0x0FF:
        node = cid - 0x80
        code = int.from_bytes(d[0:2], "little") if len(d) >= 2 else 0
        if code == 0:
            return f"EMCY node {node}: fault cleared / no error"
        reg = d[2] if len(d) > 2 else 0
        txt = f"EMCY node {node}: CANopen code 0x{code:04X}, error register 0x{reg:02X}"
        if len(d) >= 5:
            fid = int.from_bytes(d[3:5], "little")
            txt += f", Sevcon fault ID 0x{fid:04X} (bytes 3-4), data {d[5:].hex(' ')}"
        return txt
    if 0x181 <= cid <= 0x57F:
        names = {0x180: "TPDO1", 0x200: "RPDO1", 0x280: "TPDO2", 0x300: "RPDO2",
                 0x380: "TPDO3", 0x400: "RPDO3", 0x480: "TPDO4", 0x500: "RPDO4"}
        return f"{names.get(cid & 0x780, 'PDO')} node {cid & 0x7F}"
    if 0x581 <= cid <= 0x5FF:
        return f"SDO response from node {cid - 0x580}"
    if 0x601 <= cid <= 0x67F:
        return f"SDO request to node {cid - 0x600}"
    if 0x701 <= cid <= 0x77F:
        state = NMT_STATE.get(d[0] & 0x7F, f"0x{d[0]:02X}") if d else "?"
        return f"heartbeat node {cid - 0x700}: {state}"
    return ""


# ---------------------------------------------------------------- SDO client

class SdoAbort(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"SDO abort 0x{code:08X} ({SDO_ABORTS.get(code, 'unknown')})")


class Sdo:
    def __init__(self, bus, node, log, timeout=0.6):
        self.bus, self.node, self.log, self.timeout = bus, node, log, timeout

    def _xfer(self, req):
        self.bus.send(can.Message(arbitration_id=0x600 + self.node, data=req, is_extended_id=False))
        end = time.time() + self.timeout
        while time.time() < end:
            m = self.bus.recv(0.05)
            if m is None:
                continue
            self.log(m)
            if m.arbitration_id == 0x580 + self.node:
                r = bytes(m.data)
                if r[0] == 0x80:
                    raise SdoAbort(int.from_bytes(r[4:8], "little"))
                return r
        raise TimeoutError(f"no SDO response from node {self.node}")

    def read(self, idx, sub):
        r = self._xfer(bytes([0x40, idx & 0xFF, idx >> 8, sub, 0, 0, 0, 0]))
        cmd = r[0]
        if cmd & 0xE0 != 0x40:
            raise RuntimeError(f"unexpected SDO reply {r.hex(' ')}")
        if cmd & 0x02:                                   # expedited
            n = 4 - ((cmd >> 2) & 3) if cmd & 0x01 else 4
            return r[4:4 + n]
        out, toggle = b"", 0                             # segmented
        while True:
            r = self._xfer(bytes([0x60 | (toggle << 4), 0, 0, 0, 0, 0, 0, 0]))
            n = 7 - ((r[0] >> 1) & 7)
            out += r[1:1 + n]
            if r[0] & 0x01:
                return out
            toggle ^= 1

    def write_uint(self, idx, sub, value, sizes=(1, 2, 4)):
        last = None
        for size in sizes:
            cmd = {1: 0x2F, 2: 0x2B, 4: 0x23}[size]
            data = bytes([cmd, idx & 0xFF, idx >> 8, sub]) + value.to_bytes(size, "little") + bytes(4 - size)
            try:
                r = self._xfer(data)
                if r[0] == 0x60:
                    return
                raise RuntimeError(f"unexpected SDO reply {r.hex(' ')}")
            except SdoAbort as e:
                if e.code not in SIZE_MISMATCH:
                    raise
                last = e
        raise last


def read_fault_list(sdo):
    print(f"\nReading active faults from node {sdo.node} (objects 0x5300 / 0x5610)...")
    count = int.from_bytes(sdo.read(0x5300, 1), "little")
    print(f"  active faults: {count}")
    for i in range(count):
        sdo.write_uint(0x5300, 2, i)
        fid = int.from_bytes(sdo.read(0x5300, 3), "little")
        try:
            sdo.write_uint(0x5610, 1, fid, sizes=(2, 4, 1))
            desc = sdo.read(0x5610, 2).split(b"\x00")[0].decode("latin-1").strip()
        except Exception as e:
            desc = f"(no description: {e})"
        print(f"  #{i}: fault ID 0x{fid:04X}  {desc}")
    return count


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Sevcon Gen4 CAN sniffer and fault reader")
    ap.add_argument("--interface", help="slcan, seeedstudio, gs_usb, pcan (default: guess from the port)")
    ap.add_argument("--channel", help="serial port or channel (default: first USB serial port found)")
    ap.add_argument("--bitrate", type=int, help="skip the scan, e.g. 500000")
    ap.add_argument("--node", type=int, help="Gen4 node ID (default: taken from its heartbeat, else 1)")
    ap.add_argument("--read-faults", action="store_true", help="read the active-fault list over SDO")
    ap.add_argument("--silent", action="store_true", help="stay listen-only (no ACKs, no SDO)")
    ap.add_argument("--all", action="store_true", help="print every frame, not just new or changed ones")
    ap.add_argument("--scan-secs", type=float, default=1.5)
    ap.add_argument("--duration", type=float, help="stop after this many seconds")
    a = ap.parse_args()

    iface, channel = a.interface, a.channel
    if iface not in ("gs_usb", "pcan", "virtual") and not channel:
        ports, skipped = find_ports()
        for p in skipped:
            print(f"Skipping {p}: it's an Arduino, not a CAN adapter (pass --channel to override).")
        if not ports:
            sys.exit("No USB serial adapter found (/dev/cu.usbmodem*, /dev/cu.usbserial*...).\n"
                     "If yours is a candleLight/gs_usb or PCAN adapter, pass --interface gs_usb or "
                     "--interface pcan with --bitrate.")
        channel = ports[0]
        if len(ports) > 1:
            print(f"Several ports found {ports}; using {channel} (choose with --channel).")
    iface = iface or guess_interface(channel)
    print(f"Adapter: {iface} on {channel}")

    rate = a.bitrate
    if rate is None:
        if iface in ("gs_usb", "pcan"):
            sys.exit(f"{iface} has no listen-only scan here; pass --bitrate (try 500000, then 250000).")
        if iface == "virtual":
            rate = 500_000
        else:
            rate = scan_bitrate(iface, channel, a.scan_secs)
        if rate is None:
            sys.exit("\nNo traffic at any bitrate. Check: key on; CAN-H to Gen4 pin 13 and CAN-L to "
                     "its partner (swap them if unsure); adapter GND to battery negative; a 120 ohm "
                     "terminator at the adapter if the Gen4 is the only other device on the bus.")
        print(f"Bus bitrate: {rate // 1000} kbit/s")

    silent = a.silent
    if a.read_faults and silent:
        sys.exit("--read-faults needs to transmit; drop --silent.")
    bus = open_bus(iface, channel, rate, silent=silent)

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = f"sevcon_can_{stamp}.csv"
    f = open(path, "w", newline="")
    w = csv.writer(f)
    w.writerow(["t", "id", "dlc", "data", "decoded"])
    t0 = time.time()
    last = {}
    counts = {}
    hb_state = {}
    nodes = set()

    def log(m):
        if m.is_error_frame:
            return
        cid, data = m.arbitration_id, bytes(m.data)
        note = describe(m)
        w.writerow([f"{time.time() - t0:.3f}", f"0x{cid:03X}", m.dlc, data.hex(" "), note])
        counts[cid] = counts.get(cid, 0) + 1
        is_hb = 0x701 <= cid <= 0x77F
        is_emcy = 0x081 <= cid <= 0x0FF
        if is_hb:
            nodes.add(cid - 0x700)
        if is_emcy:
            nodes.add(cid - 0x80)
        if is_hb:
            show = hb_state.get(cid) != data[:1]
            hb_state[cid] = data[:1]
        else:
            show = a.all or is_emcy or last.get(cid) != data
        last[cid] = data
        if show:
            flag = ">>> " if is_emcy else "    "
            print(f"{flag}{time.time() - t0:8.3f}  0x{cid:03X}  [{m.dlc}] {data.hex(' '):<23}  {note}")

    print(f"Logging to {path}. Listening (Ctrl-C to stop)...")
    print("Tip: to catch the fault as it is raised, turn the key off for 10 s and back on now.\n")
    try:
        if a.read_faults:
            end = time.time() + 3
            while time.time() < end and not (a.node or nodes):
                m = bus.recv(0.1)
                if m is not None:
                    log(m)
            node = a.node or (min(nodes) if nodes else 1)
            if not (a.node or nodes):
                print("No heartbeat seen; assuming node 1 (set with --node).")
            try:
                read_fault_list(Sdo(bus, node, log))
            except SdoAbort as e:
                print(f"  Fault read refused: {e}.")
                if e.code in (0x06010000, 0x08000020, 0x08000021, 0x08000022):
                    print("  The Gen4 may need a DVT login (access level, object 0x5000) for this.")
            except Exception as e:
                print(f"  Fault read failed: {e}")
            print("\nListening...\n")
        while a.duration is None or time.time() - t0 < a.duration:
            m = bus.recv(0.2)
            if m is not None:
                log(m)
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()
        f.close()
        print("\nIDs seen:")
        for cid in sorted(counts):
            print(f"  0x{cid:03X}  x{counts[cid]:<6} {describe(can.Message(arbitration_id=cid, data=last[cid]))}")
        print(f"Log: {path}")


if __name__ == "__main__":
    main()
