"""Generate the KiCad schematic for the drive controller M3 Sevcon throttle and CAN isolation module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-sevcon-m3-revA"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("9d4e6f18-3a5c-4b7e-8f21-6c0a2e4b8d93")
def uid(tag):
    return Q(str(_uuid.uuid5(_ns, tag)))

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
    path = PROJ + "/drive_sevcon.kicad_sym" if nick == "drive_sevcon" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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
    """Return {number: (x, y, angle)} for pins in this unit (unit 0 = common)."""
    out = {}
    name = sym[1].split(":")[-1]
    for sub in findall(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        u = int(parts[1])
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            out[find(p, "number")[1]] = (float(at[1]), float(at[2]), int(float(at[3])))
    return out

# ------------------------------------------------------------------ geometry
def xform(px, py, ang, X, Y, rot=0, mirror=False):
    """Symbol-space pin -> schematic point and outward direction (degrees, schematic y down)."""
    if mirror:
        px, ang = -px, (180 - ang) % 360
    r = math.radians(rot)
    rx = px * math.cos(r) - py * math.sin(r)
    ry = px * math.sin(r) + py * math.cos(r)
    ang = (ang + rot) % 360
    sx, sy = X + rx, Y - ry
    # pin points from the connection point toward the body; outward is the opposite way
    out = (ang + 180) % 360
    return round(sx, 3), round(sy, 3), out

def step(x, y, d, dist):
    r = math.radians(d)
    return round(x + dist * math.cos(r), 3), round(y - dist * math.sin(r), 3)

# ------------------------------------------------------------------ design
lib_ids = {}
def need(lib_id):
    if lib_id not in lib_ids:
        lib_ids[lib_id] = load_symbol(lib_id)
    return lib_ids[lib_id]

items = []      # schematic body items
symbols = []    # symbol instances
counter = [0]

def nextuid(tag):
    counter[0] += 1
    return uid("%s-%d" % (tag, counter[0]))

def eff(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e

def place(ref, lib_id, value, footprint, X, Y, unit=1, rot=0, mirror=False, fields=None, conns=None,
          ref_at=None, val_at=None, hide_value=False):
    sym = need(lib_id)
    pins = pins_of(sym, unit)
    s = ["symbol", ["lib_id", Q(lib_id)], ["at", X, Y, rot]]
    if mirror:
        s.append(["mirror", "y"])
    s += [["unit", unit], ["exclude_from_sim", "no"], ["in_bom", "yes" if not (ref.startswith("#") or ref.startswith("H")) else "no"],
          ["on_board", "yes" if not ref.startswith("#") else "no"], ["dnp", "no"],
          ["uuid", uid("sym-%s-%d" % (ref, unit))]]
    rx, ry = ref_at if ref_at else (X, Y - 6)
    vx, vy = val_at if val_at else (X, Y + 6)
    s.append(["property", Q("Reference"), Q(ref), ["at", rx, ry, rot], eff(hide=ref.startswith("#"))])
    s.append(["property", Q("Value"), Q(value), ["at", vx, vy, rot], eff(hide=hide_value or ref.startswith("#"))])
    s.append(["property", Q("Footprint"), Q(footprint), ["at", X, Y, 0], eff(hide=True)])
    ds = find_prop(sym, "Datasheet")
    s.append(["property", Q("Datasheet"), Q(ds), ["at", X, Y, 0], eff(hide=True)])
    s.append(["property", Q("Description"), Q(find_prop(sym, "Description")), ["at", X, Y, 0], eff(hide=True)])
    for k, v in (fields or {}).items():
        s.append(["property", Q(k), Q(v), ["at", X, Y, 0], eff(hide=True)])
    for num in sorted(pins, key=lambda n: (len(n), n)):
        s.append(["pin", Q(num), ["uuid", uid("pin-%s-%d-%s" % (ref, unit, num))]])
    s.append(["instances", ["project", Q(NAME), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", unit]]]])
    symbols.append(s)
    # connections
    for num, net in (conns or {}).items():
        px, py, pa = pins[num]
        sx, sy, out = xform(px, py, pa, X, Y, rot, mirror)
        connect(sx, sy, out, net, "%s.%s" % (ref, num))
    return pins

def find_prop(sym, name):
    for p in findall(sym, "property"):
        if p[1] == name:
            return p[2]
    return ""

def wire(x1, y1, x2, y2, tag):
    items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                  ["stroke", ["width", 0], ["type", "default"]], ["uuid", nextuid("w-" + tag)]])

POWER = {"GND": "power:GND"}   # +5V is a plain net label: no PWR_FLAG needed, ULN outputs can share it
pwr_count = [0]

def connect(x, y, out, net, tag, stub=2.54):
    if net is None:
        items.append(["no_connect", ["at", x, y], ["uuid", nextuid("nc-" + tag)]])
        return
    ex, ey = step(x, y, out, stub)
    wire(x, y, ex, ey, tag)
    if net in POWER:
        pwr_count[0] += 1
        ref = "#PWR%02d" % pwr_count[0]
        place(ref, POWER[net], net, "", ex, ey, rot=(out + 90) % 360)
        return
    # label text runs away from the pin
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[out]
    items.append(["label", Q(net), ["at", ex, ey, out], ["fields_autoplaced", "yes"],
                  eff(justify=just), ["uuid", nextuid("lbl-" + tag)]])

def text(s, x, y, size=1.27):
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                  eff(size=size, justify="left top"), ["uuid", nextuid("txt")]])

# ====================================================================== M3 Sevcon throttle design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = "LED_THT:LED_D3.0mm"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
def FP_WAGO(n):
    return "TerminalBlock_WAGO:TerminalBlock_WAGO_2601-11%02d_1x%02d_P3.50mm_Horizontal" % (n, n)

def flag(net, x, y):
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

COLS = [106.68, 157.48]
ROW0, PITCH, ROWS = 35.56, 10.16, 16
cell = [0]
def gap(title=None):
    if cell[0] % len(COLS):
        cell[0] += len(COLS) - cell[0] % len(COLS)
    if title:
        r = cell[0] // len(COLS)
        text(title, COLS[0] - 25.4, ROW0 + r * PITCH - 3.81, size=1.5)
        cell[0] += len(COLS)

def two(ref, lib_id, value, fp, n1, n2, rot=90, **fields):
    c = cell[0]; cell[0] += 1
    X, Y = COLS[c % len(COLS)], ROW0 + (c // len(COLS)) * PITCH
    assert c // len(COLS) < ROWS, "grid full"
    place(ref, lib_id, value, fp, X, Y, rot=rot, fields=fields, conns={"1": n1, "2": n2},
          ref_at=(X, Y - 3.81), val_at=(X, Y + 3.81))

def R(ref, val, a, b, **f):   two(ref, "Device:R", val, FP_R, a, b, **f)
def C(ref, val, a, b, **f):   two(ref, "Device:C", val, FP_C, a, b, **f)

ISO = "ISO_GND"     # the isolated side's 0 V; wired to the Sevcon's B- at J51 pin 2

# ---- left: jumper from M1 -------------------------------------------------------------
M1_NETS = ["+5V", "GND", "+3V3", "SDA", "SCL", "SEV_CAN_TX", "SEV_CAN_RX"]
place("J50", "Connector_Generic:Conn_01x07", "From M1 J11", "", 25.4, 76.2, mirror=True,
      fields={"MPN": "WAGO 2601-1104 + WAGO 2601-1103"},
      conns={str(i + 1): n for i, n in enumerate(M1_NETS)},
      ref_at=(25.4, 62.23), val_at=(25.4, 90.17))

# ---- isolated supply ------------------------------------------------------------------
place("PS1", "drive_sevcon:B0509S-1WR3", "B0509S-1WR3", "", 198.12, 40.64,
      fields={"MPN": "Mornsun B0509S-1WR3"},
      conns={"2": "+5V", "1": "GND", "4": "ISO_9V", "3": ISO},
      ref_at=(193.04, 31.75), val_at=(203.2, 31.75))
place("U2", "Regulator_Linear:LP2950-5.0_TO92", "LP2950-5.0", "Package_TO_SOT_THT:TO-92_Inline_Wide", 246.38, 38.1,
      fields={"MPN": "TI LP2950ACZ-5.0"},
      conns={"3": "ISO_9V", "2": ISO, "1": "ISO_5V"},
      ref_at=(242.57, 31.75), val_at=(251.46, 31.75))

# ---- U1: I2C isolator, A1: DAC breakout -----------------------------------------------
place("U1", "Isolator:ISO1540", "ISO1540", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 215.9, 76.2,
      fields={"MPN": "TI ISO1540DR"},
      conns={"1": "+3V3", "2": "SDA", "3": "SCL", "4": "GND", "5": ISO, "6": "ISO_SCL", "7": "ISO_SDA", "8": "ISO_5V"},
      ref_at=(210.82, 67.31), val_at=(220.98, 67.31))
place("A1", "drive_sevcon:MCP4725_Breakout", "MCP4725 breakout", "", 215.9, 109.22,
      fields={"MPN": "Adafruit 935 or the one on the car"},
      conns={"VDD": "ISO_5V", "SDA": "ISO_SDA", "SCL": "ISO_SCL", "A0": ISO, "GND": ISO, "VOUT": "DAC_OUT"},
      ref_at=(210.82, 97.79), val_at=(223.52, 97.79))

# ---- U3: optional isolated CAN transceiver --------------------------------------------
place("U3", "Interface_CAN_LIN:ISO1050DUB", "ISO1050DUB", "Package_SO:SOP-8_6.62x9.15mm_P2.54mm", 215.9, 147.32,
      fields={"MPN": "TI ISO1050DUBR", "Note": "Do not fit: the Sevcon's CAN port is already isolated from B- (docs/vehicle-facts.md)"},
      conns={"1": "+3V3", "2": "SEV_CAN_RX", "3": "SEV_CAN_TX", "4": "GND", "5": ISO, "6": "SEV_CANL", "7": "SEV_CANH", "8": "ISO_5V"},
      ref_at=(210.82, 138.43), val_at=(222.25, 138.43))

# ---- two-pin parts --------------------------------------------------------------------
gap("Isolated supply: 5 V in, 9 V isolated, regulated to 5.0 V as the DAC's reference")
C("C1", "4.7u", "+5V", "GND")
C("C2", "4.7u", "ISO_9V", ISO)
two("C3", "Device:C_Polarized", "10u 16V", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm", "ISO_5V", ISO,
    Note="Electrolytic or tantalum: the LP2950 is not stable with a ceramic alone")
R("R1", "680", "ISO_9V", "PWR_LED", Note="About 10 mA: the converter's minimum load")
two("D1", "Device:LED", "green", FP_LED, ISO, "PWR_LED", rot=0, Note="Isolated supply is up")
gap("I2C isolator (pull-ups on the Teensy side are on M1)")
C("C4", "100n", "+3V3", "GND")
C("C5", "100n", "ISO_5V", ISO)
R("R2", "4.7k", "ISO_5V", "ISO_SDA")
R("R3", "4.7k", "ISO_5V", "ISO_SCL")
gap("Throttle output: reads 0 V whenever this board is unpowered")
R("R4", "470", "DAC_OUT", "THROTTLE")
C("C6", "100n", "THROTTLE", ISO)
R("R5", "100k", "THROTTLE", ISO)
gap("CAN, do not fit U3: the Sevcon's CAN port is already isolated from B- (measured 3 Dec 2026)")
C("C7", "100n", "+3V3", "GND")
C("C8", "100n", "ISO_5V", ISO)
R("R7", "10k", "+3V3", "SEV_CAN_TX", Note="Keeps the bus recessive while the Teensy resets")
R("R6", "120", "SEV_CANH", "CAN_TERM")
two("JP1", "Jumper:SolderJumper_2_Open", "CAN term", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    "CAN_TERM", "SEV_CANL", rot=0, Note="Close only if this board is at the end of the bus")

# ---- right: Sevcon side ---------------------------------------------------------------
place("J51", "Connector_Generic:Conn_01x04", "Sevcon", FP_WAGO(4), 276.86, 111.76,
      fields={"MPN": "WAGO 2601-1104"},
      conns={"1": "THROTTLE", "2": ISO, "3": "SEV_CANH", "4": "SEV_CANL"},
      ref_at=(276.86, 101.6), val_at=(279.4, 121.92))

for i, net in enumerate(["GND", "+5V", "+3V3", ISO]):
    flag(net, 25.4 + i * 15.24, 121.92)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 185.42,
          ref_at=(25.4 + i * 10.16, 180.34), val_at=(25.4 + i * 10.16, 190.5))

text("M3 Sevcon, throttle part. The FWD / REV / FS1 contacts stay on the existing sevcon-photomos-interface rev A board.\n"
     "Everything named ISO_ or SEV_ is at battery potential: no copper from the Teensy side may come within 4 mm of it.\n"
     "J51: pin 1 to Sevcon pin 19 (throttle), pin 2 to B1-. Pins 3 (CAN H) and 4 (CAN L): leave unwired. The Sevcon's CAN port is\n"
     "isolated from B-: wire Sevcon 8 (CAN H), 15 (CAN L) and 22 (CAN ground) to a logic-side CAN node, never to B1-.",
     20.32, 15.24)
text("A1 pads are named, not numbered: header order\n"
     "differs between makers. A0 low = address 0x62 on\n"
     "the Adafruit board; check the one on the car.", 20.32, 137.16)

sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A4")],
       ["title_block", ["title", Q("Drive controller: M3 Sevcon throttle and CAN isolation")], ["date", Q("2026-11-11")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Isolated 5 V, I2C isolator, MCP4725 throttle DAC, CAN transceiver (do not fit)")],
        ["comment", 2, Q("Module 3 of 5, with sevcon-photomos-interface rev A; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
