"""Generate the KiCad schematic for the one-board M3: the PhotoMOS contacts and their ULN2003A driver,
the isolated throttle DAC and the optional isolated CAN transceiver on one board.

Same method as ../drive-sevcon-m3-revA/tools/make_sch.py: every pin gets a short wire stub and a
net label, so the netlist is exact and readable without a hand-routed wire diagram. The file
is written in the KiCad 7 format (20230121) so the build runs on KiCad 7 and up.

The sheet is split by a dashed line: logic zone (GND, the Teensy's ground) on the left,
battery zone (ISO_GND, which is B1-) on the right. Only U1, U3, U5, U6 and PS1 sit on the line.

Connectors are Molex SL vertical headers (M3_CONN=sl, the default), as on M1 and M2: nothing on
this board carries more than a few tens of mA. M3_CONN=wago or M3_CONN=microfit swap the family.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-sevcon-m3-revB"
LIB = "m3_oneboard"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")
CONN = os.environ.get("M3_CONN", "sl")        # Zeke, 2 Dec 2026: SL where possible, WAGO only for heavy wire
assert CONN in ("sl", "wago", "microfit"), CONN

_ns = _uuid.UUID("5b1f3c2e-7d84-4a96-b0e1-2f6c8a4d9e17")
def uid(tag):
    return str(_uuid.uuid5(_ns, tag))

ROOT = uid("root")

# ------------------------------------------------------------------ libraries
_libcache = {}
def libsyms(path):
    if path not in _libcache:
        lib = parse(open(path).read())[0]
        _libcache[path] = {s[1]: s for s in findall(lib, "symbol")}
    return _libcache[path]

def load_symbol(lib_id):
    nick, name = lib_id.split(":")
    path = "%s/%s.kicad_sym" % (PROJ, LIB) if nick == LIB else "%s/%s.kicad_sym" % (SYMDIR, nick)
    syms = libsyms(path)
    s = copy.deepcopy(syms[name])
    ext = find(s, "extends")
    if ext:  # flatten a derived symbol onto its parent
        parent = copy.deepcopy(syms[ext[1]])
        parent[1] = Q(name)
        for sub in findall(parent, "symbol"):
            sub[1] = Q(sub[1].replace(ext[1] + "_", name + "_", 1))
        child_props = {p[1]: p for p in findall(s, "property")}
        for i, e in enumerate(parent):
            if isinstance(e, list) and e and e[0] == "property" and e[1] in child_props:
                parent[i] = child_props[e[1]]
        s = parent
    emb = copy.deepcopy(s)
    emb[1] = Q(lib_id)
    return emb

def pins_of(sym, unit):
    """{number: (x, y, angle)} for pins in this unit (unit 0 = common), body style 1 only."""
    out = {}
    for sub in findall(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        u, style = int(parts[1]), int(parts[2])
        if u not in (0, unit) or style == 2:
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            out[find(p, "number")[1]] = (float(at[1]), float(at[2]), int(float(at[3])))
    return out

def find_prop(sym, name):
    for p in findall(sym, "property"):
        if p[1] == name:
            return p[2]
    return ""

# ------------------------------------------------------------------ geometry
def xform(px, py, ang, X, Y, rot=0, mirror=False):
    if mirror:
        px, ang = -px, (180 - ang) % 360
    r = math.radians(rot)
    rx = px * math.cos(r) - py * math.sin(r)
    ry = px * math.sin(r) + py * math.cos(r)
    ang = (ang + rot) % 360
    return round(X + rx, 3), round(Y - ry, 3), (ang + 180) % 360

def step(x, y, d, dist):
    r = math.radians(d)
    return round(x + dist * math.cos(r), 3), round(y - dist * math.sin(r), 3)

# ------------------------------------------------------------------ writer (KiCad 7 tokens)
lib_ids = {}
def need(lib_id):
    if lib_id not in lib_ids:
        lib_ids[lib_id] = load_symbol(lib_id)
    return lib_ids[lib_id]

items, symbols, counter = [], [], [0]
def nextuid(tag):
    counter[0] += 1
    return uid("%s-%d" % (tag, counter[0]))

def eff(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append("hide")
    return e

def place(ref, lib_id, value, footprint, X, Y, unit=1, rot=0, mirror=False, fields=None, conns=None,
          ref_at=None, val_at=None, hide_value=False):
    sym = need(lib_id)
    pins = pins_of(sym, unit)
    virtual = ref.startswith("#")
    s = ["symbol", ["lib_id", Q(lib_id)], ["at", X, Y, rot]]
    if mirror:
        s.append(["mirror", "y"])
    s += [["unit", unit], ["in_bom", "no" if virtual or ref.startswith("H") else "yes"],
          ["on_board", "no" if virtual else "yes"], ["dnp", "no"], ["uuid", uid("sym-%s-%d" % (ref, unit))]]
    rx, ry = ref_at if ref_at else (X, Y - 6)
    vx, vy = val_at if val_at else (X, Y + 6)
    s.append(["property", Q("Reference"), Q(ref), ["at", rx, ry, rot], eff(hide=virtual)])
    s.append(["property", Q("Value"), Q(value), ["at", vx, vy, rot], eff(hide=hide_value or virtual)])
    s.append(["property", Q("Footprint"), Q(footprint), ["at", X, Y, 0], eff(hide=True)])
    s.append(["property", Q("Datasheet"), Q(find_prop(sym, "Datasheet")), ["at", X, Y, 0], eff(hide=True)])
    for k, v in (fields or {}).items():
        s.append(["property", Q(k), Q(v), ["at", X, Y, 0], eff(hide=True)])
    for num in sorted(pins, key=lambda n: (len(n), n)):
        s.append(["pin", Q(num), ["uuid", uid("pin-%s-%d-%s" % (ref, unit, num))]])
    s.append(["instances", ["project", Q(NAME), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", unit]]]])
    symbols.append(s)
    for num, net in (conns or {}).items():
        px, py, pa = pins[num]
        sx, sy, out = xform(px, py, pa, X, Y, rot, mirror)
        connect(sx, sy, out, net, "%s.%d.%s" % (ref, unit, num))
    missing = set(pins) - set(conns or {})
    assert not missing or ref.startswith("#") or ref.startswith("H"), (ref, unit, missing)
    return pins

def wire(x1, y1, x2, y2, tag):
    items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                  ["stroke", ["width", 0], ["type", "default"]], ["uuid", nextuid("w-" + tag)]])

POWER = {"GND": "power:GND"}
pwr_count = [0]

def connect(x, y, out, net, tag, stub=2.54):
    if net is None:
        items.append(["no_connect", ["at", x, y], ["uuid", nextuid("nc-" + tag)]])
        return
    ex, ey = step(x, y, out, stub)
    wire(x, y, ex, ey, tag)
    if net in POWER:
        pwr_count[0] += 1
        place("#PWR%02d" % pwr_count[0], POWER[net], net, "", ex, ey, rot=(out + 90) % 360)
        return
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[out]
    items.append(["label", Q(net), ["at", ex, ey, out], ["fields_autoplaced"],
                  eff(justify=just), ["uuid", nextuid("lbl-" + tag)]])

def text(s, x, y, size=1.27):
    items.append(["text", Q(s), ["at", x, y, 0], eff(size=size, justify="left top"), ["uuid", nextuid("txt")]])

def dashed(x1, y1, x2, y2, width=0.5):
    items.append(["polyline", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                  ["stroke", ["width", width], ["type", "dash"]], ["uuid", nextuid("poly")]])

# ====================================================================== footprints
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = LIB + ":LED_D3_Milled"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
FP_PM = LIB + ":Panasonic_AQW21xEHA_SMD"

def FP_CONN(n):
    """Field connector footprint and MPN for n poles, by the CONN switch."""
    if CONN == "sl":    # milled-board footprints from tools/make_fp.py; sizes chosen from the headers Zeke owns (2, 5 and 8 pin)
        return LIB + ":SL_1x%02d_Milled" % n, "Molex 70543-%04d" % (n - 1)
    if CONN == "wago":
        return LIB + ":WAGO_2601_1x%02d_Horizontal_Milled" % n, "WAGO 2601-11%02d" % n
    return ("Connector_Molex:Molex_Micro-Fit_3.0_43650-%02d15_1x%02d_P3.00mm_Vertical" % (n, n),
            "Molex 43650-%02d15, mate 43645-%02d00 + 43030-0007" % (n, n))

def conn(ref, value, X, Y, nets, mirror):
    n = len(nets)
    fp, mpn = FP_CONN(n)
    h = 2.54 * n / 2
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, fp, X, Y, mirror=mirror,
          fields={"MPN": mpn}, conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - h - 5.08), val_at=(X, Y + h + 5.08))

def flag(net, x, y):
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

# two-pin parts sit in a grid per zone; each grid is a list of columns and a start row
class Grid:
    def __init__(self, cols, row0, pitch=10.16, rows=24):
        self.cols, self.row0, self.pitch, self.rows, self.c = cols, row0, pitch, rows, 0
    def heading(self, title):
        if self.c % len(self.cols):
            self.c += len(self.cols) - self.c % len(self.cols)
        r = self.c // len(self.cols)
        text(title, self.cols[0] - 12.7, self.row0 + r * self.pitch - 3.81, size=1.5)
        self.c += len(self.cols)
    def two(self, ref, lib_id, value, fp, n1, n2, rot=90, **fields):
        c = self.c; self.c += 1
        X, Y = self.cols[c % len(self.cols)], self.row0 + (c // len(self.cols)) * self.pitch
        assert c // len(self.cols) < self.rows, "grid full"
        place(ref, lib_id, value, fp, X, Y, rot=rot, fields=fields, conns={"1": n1, "2": n2},
              ref_at=(X, Y - 3.81), val_at=(X, Y + 3.81))
    def R(self, ref, val, a, b, **f): self.two(ref, "Device:R", val, FP_R, a, b, **f)
    def C(self, ref, val, a, b, **f): self.two(ref, "Device:C", val, FP_C, a, b, **f)

ISO = "ISO_GND"     # battery zone 0 V; it is B1-, reached through J64 pin 2
DIV = 203.2          # the isolation line on the sheet

# ====================================================================== logic zone
conn("J60", "From M1 J11", 25.4, 58.42, ["GND", "SDA", "SCL", "FWD", "REV", "FS1", "+3V3", "+5V"], mirror=True)
conn("J61", "From M1 J14 (CAN, optional)", 25.4, 99.06, ["SEV_CAN_RX", "SEV_CAN_TX"], mirror=True)
conn("J62", "From M2 J41", 25.4, 124.46, ["+5V_SAFE", "GND"], mirror=True)
place("J65", "Connector_Generic:Conn_01x02", "Spare command", LIB + ":PinHeader_1x02_Milled",
      25.4, 152.4, mirror=True, fields={"Note": "Optional 0.1 in header for the SPARE channel; leave off if unused"},
      conns={"1": "SPARE_IN", "2": "GND"}, ref_at=(25.4, 144.78), val_at=(25.4, 160.02))

# ULN2003A (DIP-16). Channels 1, 3, 5 and 7 each sink one PhotoMOS LED's cathode; the anodes are fed from
# +5V_SAFE. Inputs have the chip's own 2.7k series resistor and pull-down, so a floating or unpowered pin reads
# off and nothing can back-power +5V_SAFE through them.
# Channels 2, 4 and 6 are deliberately unused, inputs to GND and outputs to +5V_SAFE, as on the PhotoMOS rev A
# board: on one copper layer that puts a +5V_SAFE pad between every pair of cathode pads, joined under the chip,
# so each LED resistor reaches its supply without crossing a cathode track. An off output tied to its own
# clamp rail carries nothing.
place("U4", "Transistor_Array:ULN2003A", "ULN2003A", LIB + ":DIP-16_Milled", 154.94, 78.74,
      fields={"MPN": "TI ULN2003AN", "Note": "DIP-16, soldered or in a socket"},
      conns={"1": "FS1", "3": "REV", "5": "FWD", "7": "SPARE_IN", "2": "GND", "4": "GND", "6": "GND", "8": "GND",
             "16": "K_FS1", "14": "K_REV", "12": "K_FWD", "10": "K_SPARE",
             "15": "+5V_SAFE", "13": "+5V_SAFE", "11": "+5V_SAFE", "9": "+5V_SAFE"},
      ref_at=(149.86, 60.96), val_at=(160.02, 60.96))

L = Grid([66.04, 104.14], 38.1)
L.heading("PhotoMOS LED anodes from +5V_SAFE (see README for the current)")
for i, ch in enumerate(("FWD", "REV", "FS1", "SPARE")):
    L.R("R2%d" % i, "330", "+5V_SAFE", "A_" + ch)
L.heading("Bypass on the logic side")
L.C("C10", "100n", "+5V_SAFE", "GND", Note="+5V_SAFE rail, near R20 to R23")
L.C("C1", "4.7u", "+5V", "GND", Note="PS1 input")
L.C("C4", "100n", "+3V3", "GND", Note="U1 side 1")
L.C("C7", "100n", "+3V3", "GND", Note="U3 side 1, not used")
L.R("R7", "10k", "+3V3", "SEV_CAN_TX", Note="Not used. Keeps the bus recessive while the Teensy resets")

# ====================================================================== the bridging parts, on the line
# U5 = REV (unit 1) + FS1 (unit 2); U6 = SPARE (unit 1) + FWD (unit 2). LED anode 1/3, cathode 2/4, contacts 8-7 / 6-5.
# The pairing and which contact pin is which follow the board: seen from the plain side the copper-side chips
# run pin 4 to pin 1 down the logic edge and pin 5 to pin 8 down the battery edge, and the channels come out
# in J60's and J63's order. A PhotoMOS contact has no polarity.
PM = [("U6", 2, "FWD", {"6": "FWD_A", "5": ISO}), ("U5", 1, "REV", {"7": "REV_A", "8": ISO}),
      ("U5", 2, "FS1", {"5": "FS1_A", "6": "FS1_RTN"}), ("U6", 1, "SPARE", {"8": "SPARE_A", "7": "SPARE_B"})]
for i, (u, unit, ch, contacts) in enumerate(PM):
    Y = 40.64 + i * 22.86
    an, kn = ("1", "2") if unit == 1 else ("3", "4")
    cn = {an: "A_" + ch, kn: "K_" + ch}; cn.update(contacts)
    place(u, LIB + ":AQW210EHA", "AQW210EHA", FP_PM, DIV, Y, unit=unit, fields={"MPN": "Panasonic AQW210EHA"},
          conns=cn, ref_at=(DIV, Y - 7.62), val_at=(DIV, Y + 7.62))

place("U1", "Isolator:ISO1540", "ISO1540", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", DIV, 139.7,
      fields={"MPN": "TI ISO1540DR"},
      conns={"1": "+3V3", "2": "SDA", "3": "SCL", "4": "GND", "5": ISO, "6": "ISO_SCL", "7": "ISO_SDA", "8": "ISO_5V"},
      ref_at=(DIV, 129.54), val_at=(DIV, 149.86))
place("PS1", LIB + ":B0509S-1WR3", "NME0509SC", LIB + ":SIP-4_DCDC_Milled",
      DIV, 172.72, fields={"MPN": "Murata NME0509SC", "Note": "Mornsun B0509S-1WR3 fits the same pads"},
      conns={"2": "+5V", "1": "GND", "4": "ISO_9V", "3": ISO}, ref_at=(DIV, 162.56), val_at=(DIV, 182.88))
place("U3", "Interface_CAN_LIN:ISO1050DUB", "ISO1050DUB", "Package_SO:SOP-8_6.62x9.15mm_P2.54mm", DIV, 205.74,
      fields={"MPN": "TI ISO1050DUBR", "Note": "Do not fit: the Sevcon's CAN port is already isolated from B- (docs/vehicle-facts.md)"},
      conns={"1": "+3V3", "2": "SEV_CAN_RX", "3": "SEV_CAN_TX", "4": "GND", "5": ISO, "6": "SEV_CANL", "7": "SEV_CANH", "8": "ISO_5V"},
      ref_at=(DIV, 195.58), val_at=(DIV, 215.9))

# ====================================================================== battery zone
place("U2", "Regulator_Linear:LP2950-5.0_TO92", "LP2950-5.0", LIB + ":TO-92_Wide_Milled", 261.62, 172.72,
      fields={"MPN": "TI LP2950ACZ-5.0"}, conns={"3": "ISO_9V", "2": ISO, "1": "ISO_5V"},
      ref_at=(261.62, 165.1), val_at=(270.51, 165.1))
place("A1", LIB + ":MCP4725_Breakout", "MCP4725 breakout", LIB + ":PinSocket_1x06_Milled",
      261.62, 139.7, fields={"MPN": "Adafruit 935 or the one on the car", "Note": "Pin order assumed Adafruit 935: check. Solder its header pins straight in, or fit a 6-pin socket"},
      conns={"1": "ISO_5V", "4": "ISO_SDA", "3": "ISO_SCL", "5": ISO, "2": ISO, "6": "DAC_OUT"},
      ref_at=(261.62, 127.0), val_at=(261.62, 152.4))

B = Grid([307.34, 345.44], 38.1)
B.heading("Isolated supply: 9 V isolated, regulated to 5.0 V, the DAC's reference")
B.C("C2", "4.7u", "ISO_9V", ISO)
B.two("C3", "Device:C_Polarized", "10u 16V", LIB + ":CP_D5_P2_Milled", "ISO_5V", ISO,
      Note="Electrolytic or tantalum: the LP2950 is not stable with a ceramic alone")
B.R("R1", "680", "ISO_9V", "PWR_LED", Note="About 10 mA: the converter's minimum load")
B.two("D1", "Device:LED", "green", FP_LED, ISO, "PWR_LED", rot=0, Note="Isolated supply is up")
B.heading("I2C, isolated side")
B.C("C5", "100n", "ISO_5V", ISO)
B.R("R2", "4.7k", "ISO_5V", "ISO_SDA")
B.R("R3", "4.7k", "ISO_5V", "ISO_SCL")
B.heading("Throttle: 0 V whenever the isolated side is unpowered")
B.R("R4", "470", "DAC_OUT", "THROTTLE")
B.C("C6", "100n", "THROTTLE", ISO)
B.R("R5", "100k", "THROTTLE", ISO)
B.heading("CAN, do not fit U3: the Sevcon's CAN port is already isolated from B- (measured 3 Dec 2026)")
B.C("C8", "100n", "ISO_5V", ISO, Note="U3 side 2, not used")
B.R("R6", "120", "SEV_CANH", "CAN_TERM", Note="Not used")
B.two("JP1", "Jumper:SolderJumper_2_Open", "CAN term", LIB + ":PinHeader_1x02_Milled",
      "CAN_TERM", "SEV_CANL", rot=0, Note="Two holes 2.54 mm apart (a solder-jumper gap is too fine to mill): fit a header and shunt, or a wire, only if this board is at the end of the bus")

conn("J63", "Sevcon switches", 396.24, 53.34, ["FS1_A", "FS1_RTN", "REV_A", None, "FWD_A"], mirror=False)
conn("J66", "Spare contact (optional)", 396.24, 83.82, ["SPARE_A", "SPARE_B"], mirror=False)
conn("J64", "Sevcon throttle and CAN", 396.24, 114.3, ["THROTTLE", ISO, ISO, "SEV_CANL", "SEV_CANH"], mirror=False)

# ====================================================================== flags, holes, notes
for i, net in enumerate(["GND", "+5V", "+3V3"]):    # no flag on +5V_SAFE: U4's parked outputs share it
    flag(net, 25.4 + i * 17.78, 182.88)
flag(ISO, 307.34, 203.2)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 210.82,
          ref_at=(25.4 + i * 10.16, 205.74), val_at=(25.4 + i * 10.16, 215.9))

dashed(DIV, 22.86, DIV, 228.6)
text("LOGIC ZONE: GND, the Teensy's ground", 20.32, 22.86, size=2)
text("BATTERY ZONE: ISO_GND = B1- (traction battery negative)", DIV + 5.08, 22.86, size=2)
text("Only U1, U3, U5, U6 and PS1 cross the line. In layout: a gap well over 4 mm with no copper in it,\n"
     "nothing routed under the bridging parts, and consider a milled slot under U1 and U3.", DIV + 5.08, 236.22)
text("J63: 1 Sevcon 3 (FS1)  2 e-stop pole 1, then B1-  3 Sevcon 11 (REV)  4 unused  5 Sevcon 18 (FWD)\n"
     "J66: spare contact pair\n"
     "J64: 1 Sevcon 19 (throttle)  2, 3 B1-  4 (CAN L), 5 (CAN H): leave unwired\n"
     "     The Sevcon's CAN port is isolated from B-. Wire Sevcon 8 (CAN H), 15 (CAN L) and 22 (CAN ground)\n"
     "     to a logic-side CAN node, CAN ground to logic GND, never to B1-. Sevcon 23 is the termination link.\n"
     "FWD and REV contacts return to ISO_GND on the board; FS1 returns only through the e-stop.", 297.18, 162.56)
text("J62 is pin for pin with M2 rev A's J41. +5V_SAFE is the loop-fed rail after the neutral switch, e-stop pole 2\n"
     "and M2's Q2, so the PhotoMOS LED current still flows through both switches, and M2 can cut it.\n"
     "Connectors: %s (M3_CONN in tools/build.sh). J60 to J64 and J66 are all signal level." % CONN,
     20.32, 228.6)

sch = ["kicad_sch", ["version", 20230121], ["generator", "eeschema"],
       ["uuid", ROOT], ["paper", Q("A3")],
       ["title_block", ["title", Q("Drive controller: M3 Sevcon, one board")], ["date", Q("2026-12-02")],
        ["rev", Q("B")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("ULN2003A-driven PhotoMOS switches, isolated throttle DAC, CAN transceiver (do not fit)")],
        ["comment", 2, Q("Merges sevcon-photomos-interface rev A and drive-sevcon-m3-revA rev A; not laid out")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])

def unquote_uuids(x):
    if isinstance(x, list):
        if len(x) == 2 and x[0] == "uuid":
            x[1] = str(x[1])
        for e in x:
            unquote_uuids(e)
unquote_uuids(sch)
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("connectors:", CONN, " symbols placed:", len(symbols), " items:", len(items))
