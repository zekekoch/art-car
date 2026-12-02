"""Generate the KiCad schematic for the one-board M3: the PhotoMOS contacts, the 74HCT08 gating,
the isolated throttle DAC and the optional isolated CAN transceiver on one board.

Same method as ../drive-sevcon-m3/tools/make_sch.py: every pin gets a short wire stub and a
net label, so the netlist is exact and readable without a hand-routed wire diagram. The file
is written in the KiCad 7 format (20230121) so the build runs on KiCad 7 and up.

The sheet is split by a dashed line: logic zone (GND, the Teensy's ground) on the left,
battery zone (ISO_GND, which is B1-) on the right. Only U1, U3, U5, U6 and PS1 sit on the line.

CONNECTOR STYLE IS NOT DECIDED. Set M3_CONN=wago (WAGO 2601 lever blocks, milled pads) or
M3_CONN=microfit (Molex Micro-Fit 3.0, latching, pluggable) before running; see CONN below.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-sevcon-m3-oneboard"
LIB = "m3_oneboard"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")
CONN = os.environ.get("M3_CONN", "wago")      # placeholder until Zeke picks; see README "Connectors"
assert CONN in ("wago", "microfit"), CONN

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
FP_LED = "LED_THT:LED_D3.0mm"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
FP_PM = LIB + ":Panasonic_AQW21xEHA_SMD"

def FP_CONN(n):
    """Field connector footprint and MPN for n poles, by the CONN switch."""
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
conn("J62", "From M2 (next rev)", 25.4, 124.46, ["LOOP_5V", "M2_OK", "GND"], mirror=True)
place("J65", "Connector_Generic:Conn_01x02", "Spare command", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
      25.4, 152.4, mirror=True, fields={"Note": "Optional 0.1 in header for the SPARE channel; leave off if unused"},
      conns={"1": "SPARE_IN", "2": "GND"}, ref_at=(25.4, 144.78), val_at=(25.4, 160.02))

# 74HCT08: each gate ANDs one command with M2's OK and sources its PhotoMOS LED
GATES = [(1, "1", "2", "3", "FWD"), (2, "4", "5", "6", "REV"), (3, "9", "10", "8", "FS1"), (4, "12", "13", "11", "SPARE")]
for unit, a, b, y, ch in GATES:
    Y = 40.64 + (unit - 1) * 22.86
    place("U4", LIB + ":74HCT08", "74HCT08", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", 154.94, Y, unit=unit,
          fields={"MPN": "TI SN74HCT08DR"}, conns={a: ch + "_G", b: "OK_G", y: "DRV_" + ch},
          ref_at=(154.94, Y - 6.35), val_at=(154.94, Y + 6.35))
place("U4", LIB + ":74HCT08", "74HCT08", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", 154.94, 139.7, unit=5,
      fields={"MPN": "TI SN74HCT08DR"}, conns={"14": "LOOP_5V", "7": "GND"},
      ref_at=(160.02, 132.08), val_at=(160.02, 147.32))

L = Grid([66.04, 104.14], 38.1)
L.heading("Gate inputs: 10k in series against back-powering, 100k to GND so a floating input reads off")
for ch, src in (("FWD", "FWD"), ("REV", "REV"), ("FS1", "FS1"), ("SPARE", "SPARE_IN")):
    L.R("R1%d" % ("FWD REV FS1 SPARE".split().index(ch)), "10k", src, ch + "_G")
    L.R("R1%d" % (5 + "FWD REV FS1 SPARE".split().index(ch)), "100k", ch + "_G", "GND")
L.R("R14", "10k", "M2_OK", "OK_G", Note="One series resistor for all four B inputs")
L.R("R19", "100k", "OK_G", "GND", Note="OK pulled down at the gate: reset, unprogrammed or broken wire all read off")
L.heading("PhotoMOS LED drive from each gate output (see README for the current)")
for i, ch in enumerate(("FWD", "REV", "FS1", "SPARE")):
    L.R("R2%d" % i, "390", "DRV_" + ch, "A_" + ch)
L.heading("Bypass on the logic side")
L.C("C10", "100n", "LOOP_5V", "GND", Note="U4")
L.C("C1", "4.7u", "+5V", "GND", Note="PS1 input")
L.C("C4", "100n", "+3V3", "GND", Note="U1 side 1")
L.C("C7", "100n", "+3V3", "GND", Note="U3 side 1, optional")
L.R("R7", "10k", "+3V3", "SEV_CAN_TX", Note="Optional. Keeps the bus recessive while the Teensy resets")

# ====================================================================== the bridging parts, on the line
# U5 = FWD (unit 1) + REV (unit 2); U6 = FS1 + SPARE. LED anode 1/3, cathode 2/4, contacts 8-7 / 6-5.
PM = [("U5", 1, "FWD", "FWD_A", ISO), ("U5", 2, "REV", "REV_A", ISO),
      ("U6", 1, "FS1", "FS1_A", "FS1_RTN"), ("U6", 2, "SPARE", "SPARE_A", "SPARE_B")]
for i, (u, unit, ch, na, nb) in enumerate(PM):
    Y = 40.64 + i * 22.86
    an, kn, o1, o2 = ("1", "2", "8", "7") if unit == 1 else ("3", "4", "6", "5")
    place(u, LIB + ":AQW210EHA", "AQW210EHA", FP_PM, DIV, Y, unit=unit, fields={"MPN": "Panasonic AQW210EHA"},
          conns={an: "A_" + ch, kn: "GND", o1: na, o2: nb}, ref_at=(DIV, Y - 7.62), val_at=(DIV, Y + 7.62))

place("U1", "Isolator:ISO1540", "ISO1540", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", DIV, 139.7,
      fields={"MPN": "TI ISO1540DR"},
      conns={"1": "+3V3", "2": "SDA", "3": "SCL", "4": "GND", "5": ISO, "6": "ISO_SCL", "7": "ISO_SDA", "8": "ISO_5V"},
      ref_at=(DIV, 129.54), val_at=(DIV, 149.86))
place("PS1", LIB + ":B0509S-1WR3", "B0509S-1WR3", "Converter_DCDC:Converter_DCDC_TRACO_TME_03xxS_05xxS_12xxS_Single_THT",
      DIV, 172.72, fields={"MPN": "Mornsun B0509S-1WR3", "Note": "Footprint is Traco TME SIP-4 (same pinout and pitch); check the body"},
      conns={"2": "+5V", "1": "GND", "4": "ISO_9V", "3": ISO}, ref_at=(DIV, 162.56), val_at=(DIV, 182.88))
place("U3", "Interface_CAN_LIN:ISO1050DUB", "ISO1050DUB", "Package_SO:SOP-8_6.62x9.15mm_P2.54mm", DIV, 205.74,
      fields={"MPN": "TI ISO1050DUBR", "Note": "Optional: fit only to read the Sevcon over CAN"},
      conns={"1": "+3V3", "2": "SEV_CAN_RX", "3": "SEV_CAN_TX", "4": "GND", "5": ISO, "6": "SEV_CANL", "7": "SEV_CANH", "8": "ISO_5V"},
      ref_at=(DIV, 195.58), val_at=(DIV, 215.9))

# ====================================================================== battery zone
place("U2", "Regulator_Linear:LP2950-5.0_TO92", "LP2950-5.0", "Package_TO_SOT_THT:TO-92_Inline_Wide", 261.62, 172.72,
      fields={"MPN": "TI LP2950ACZ-5.0"}, conns={"3": "ISO_9V", "2": ISO, "1": "ISO_5V"},
      ref_at=(261.62, 165.1), val_at=(270.51, 165.1))
place("A1", LIB + ":MCP4725_Breakout", "MCP4725 breakout", "Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical",
      261.62, 139.7, fields={"MPN": "Adafruit 935 or the one on the car", "Note": "Pin order assumed Adafruit 935: check"},
      conns={"1": "ISO_5V", "4": "ISO_SDA", "3": "ISO_SCL", "5": ISO, "2": ISO, "6": "DAC_OUT"},
      ref_at=(261.62, 127.0), val_at=(261.62, 152.4))

B = Grid([307.34, 345.44], 38.1)
B.heading("Isolated supply: 9 V isolated, regulated to 5.0 V, the DAC's reference")
B.C("C2", "4.7u", "ISO_9V", ISO)
B.two("C3", "Device:C_Polarized", "10u 16V", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm", "ISO_5V", ISO,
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
B.heading("Optional CAN: leave U3, C7, C8, R6, R7 and JP1 off unless you want Sevcon telemetry")
B.C("C8", "100n", "ISO_5V", ISO, Note="U3 side 2, optional")
B.R("R6", "120", "SEV_CANH", "CAN_TERM", Note="Optional")
B.two("JP1", "Jumper:SolderJumper_2_Open", "CAN term", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
      "CAN_TERM", "SEV_CANL", rot=0, Note="Close only if this board is at the end of the bus")

conn("J63", "Sevcon switches", 396.24, 58.42, ["FWD_A", "REV_A", "FS1_A", "FS1_RTN", "SPARE_A", "SPARE_B"], mirror=False)
conn("J64", "Sevcon throttle and CAN", 396.24, 101.6, ["THROTTLE", ISO, "SEV_CANH", "SEV_CANL"], mirror=False)

# ====================================================================== flags, holes, notes
for i, net in enumerate(["GND", "+5V", "+3V3", "LOOP_5V"]):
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
text("J63: 1 Sevcon 18 (FWD)  2 Sevcon 11 (REV)  3 Sevcon 3 (FS1)  4 e-stop pole 1, then B1-\n"
     "     5, 6 spare contact pair\n"
     "J64: 1 Sevcon 19 (throttle)  2 B1-  3 Sevcon 8 (CAN H)  4 Sevcon 15 (CAN L)\n"
     "     Sevcon 23 is the termination link, not CAN L: jumper 23 to 15 to terminate at the Sevcon.\n"
     "FWD and REV contacts return to ISO_GND on the board; FS1 returns only through the e-stop.", 297.18, 162.56)
text("J62 pin order is an assumption: M2's next rev isn't drawn yet. LOOP_5V is LOOP_C, after the neutral\n"
     "switch and e-stop pole 2, so the PhotoMOS LED current still flows through both switches.\n"
     "Connector style is open: footprints are %s placeholders, swapped by M3_CONN in tools/build.sh." % CONN,
     20.32, 228.6)

sch = ["kicad_sch", ["version", 20230121], ["generator", "eeschema"],
       ["uuid", ROOT], ["paper", Q("A3")],
       ["title_block", ["title", Q("Drive controller: M3 Sevcon, one board")], ["date", Q("2026-12-02")],
        ["rev", Q("B")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("74HCT08-gated PhotoMOS switches, isolated throttle DAC, optional isolated CAN")],
        ["comment", 2, Q("Merges sevcon-photomos-interface rev A and drive-sevcon-m3 rev A; not laid out")]],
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
