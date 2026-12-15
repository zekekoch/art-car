"""Generate the KiCad schematic for the drive controller M1 Core module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-core-m1"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("7c1a4d2f-3e8b-4d66-8b9f-6f1d2c3b4e5a")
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
    path = PROJ + "/drive_core.kicad_sym" if nick == "drive_core" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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

# ====================================================================== M1 Core design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = "LED_THT:LED_D3.0mm"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
# Connectors built from two shorter SL headers (the long ones were not in stock): ref -> (pins, pins).
# Remove an entry to go back to one header; the placement and routing files then need the old positions.
SPLIT = {"J11": (4, 4), "J12": (5, 5), "J13": (4, 3)}
def FP_SL(n, ref=None):
    if ref in SPLIT:
        return "drive_core:SL_1x%02d_Split_%d_%d_Milled" % ((n,) + SPLIT[ref])
    return "drive_core:SL_1x%02d_Milled" % n
def FP_ST(n):
    return "drive_core:WAGO_2601_1x%02d_Horizontal_Milled" % n

def flag(net, x, y):
    """PWR_FLAG on a net that is fed through passive parts."""
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

# ---- two-pin parts go in a grid, left of the Teensy -------------------------------
COLS = [105.41, 157.48]
ROW0, PITCH, ROWS = 38.1, 10.16, 23
cell = [0]
def gap(title=None):
    """Start a new group: skip to the next row start, optionally with a heading."""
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

def R(ref, val, a, b):   two(ref, "Device:R", val, FP_R, a, b)
def C(ref, val, a, b):   two(ref, "Device:C", val, FP_C, a, b)

# ---- U1: Teensy 4.1 -------------------------------------------------------------------
TEENSY = {  # pin name -> net (None = no connect)
    "0": None, "1": None, "2": "FWD", "3": "REV", "4": "FS1", "5": None,
    "6": "STEP", "7": "DIR", "8": "ENA", "9": "ALARM", "10": "INPOS",
    "11": "BRAKE_PWM", "12": "BRAKE_DIR", "24": "BRAKE_FAULT",
    "25": None, "26": None, "27": "STEER_POT", "28": "HEARTBEAT", "29": "LIGHTS_TX",
    "30": "SEV_CAN_RX", "31": "SEV_CAN_TX", "32": "SAFE_OK_3V3", "33": "NEUTRAL_3V3",
    "34": None, "35": None, "36": None, "37": None,
    "38": None, "39": None, "40": None, "41": None, "13": None,
    "14/A0": "BRAKE_CS", "15/A1": "BRAKE_POT", "16/A2": None, "17/A3": "SENSE_24V",
    "18/SDA": "SDA", "19/SCL": "SCL", "20/A6": "SENSE_12V", "21/A7": None,
    "22": "CAN_TX", "23": "CAN_RX",
    "GND": "GND", "3V3": "+3V3", "VIN": "TEENSY_VIN",
}
tsym = need("drive_core:Teensy4.1")
tconn = {}
for sub in findall(tsym, "symbol"):
    for p in findall(sub, "pin"):
        tconn[find(p, "number")[1]] = TEENSY[find(p, "name")[1]]
assert len(tconn) == 48
# The Teensy's two 3V3 pins are joined on the Teensy itself. The second one (pad 15, lower row) feeds J12
# on its own net, so the board does not need copper between the two pins.
tconn["15"] = "+3V3_B"
UX, UY = 261.62, 139.7
place("U1", "drive_core:Teensy4.1", "Teensy 4.1", "drive_core:Teensy41_Sockets_Milled", UX, UY,
      fields={"MPN": "PJRC TEENSY41", "Note": "On two 1x24 socket strips"},
      conns=tconn, ref_at=(UX, UY - 35.56), val_at=(UX, UY + 35.56))

# ---- left column: connectors and ICs ------------------------------------------------
place("J1", "Connector_Generic:Conn_01x04", "Power in", FP_ST(4), 25.4, 45.72, mirror=True,
      fields={"MPN": "WAGO 2601-1104", "Note": "Carries the brake current; 16 AWG"},
      conns={"1": "GND", "2": "GND", "3": "+24V_IN", "4": "+12V_IN"},
      ref_at=(25.4, 35.56), val_at=(25.4, 55.88))

place("U2", "Converter_DCDC:TSR_1-2450", "TSR 1-2450", "drive_core:TSR-1_Milled",
      45.72, 86.36, fields={"MPN": "Traco TSR 1-2450"},
      conns={"1": "VM", "2": "GND", "3": "+5V"}, ref_at=(45.72, 78.74), val_at=(45.72, 96.52))

place("U3", "Regulator_Linear:MCP1700x-330xxTO", "MCP1700-3302E/TO", "drive_core:TO-92_Wide_Milled",
      45.72, 124.46, fields={"MPN": "Microchip MCP1700-3302E/TO"},
      conns={"1": "GND", "2": "+5V", "3": "+3V3_SENS"}, ref_at=(33.02, 116.84), val_at=(45.72, 134.62))

place("Q1", "Transistor_BJT:2N3904", "2N3904", "drive_core:TO-92_Wide_Milled", 45.72, 162.56,
      conns={"1": "GND", "2": "LIGHTS_B", "3": "LIGHTS_TX_N"}, ref_at=(53.34, 157.48), val_at=(53.34, 167.64))

place("U4", "Interface_CAN_LIN:SN65HVD230", "SN65HVD230D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
      45.72, 205.74, fields={"MPN": "TI SN65HVD230DR"},
      conns={"1": "CAN_TX", "2": "GND", "3": "+3V3", "4": "CAN_RX", "5": None,
             "6": "CTRL_CANL", "7": "CTRL_CANH", "8": "CAN_RS"},
      ref_at=(33.02, 193.04), val_at=(58.42, 218.44))

# ---- two-pin parts ------------------------------------------------------------------
gap("Supply: 24 V and 12 V diode-OR into VM")
two("D1", "Device:D_Schottky", "MBR1045", "drive_core:TO-220-2_Milled", "VM", "+24V_IN", rot=0, MPN="MBR1045")
two("D2", "Device:D_Schottky", "MBR1045", "drive_core:TO-220-2_Milled", "VM", "+12V_IN", rot=0, MPN="MBR1045")
two("D3", "Device:D_Zener", "SMBJ33A", "Diode_SMD:D_SMB", "VM", "GND", rot=0, MPN="SMBJ33A", Note="TVS, unidirectional")
two("C1", "Device:C_Polarized", "470u 50V", "drive_core:CP_D10_P5_Milled", "VM", "GND")
C("C2", "10u 50V", "VM", "GND")
C("C3", "10u 16V", "+5V", "GND")
two("D4", "Device:D_Schottky", "1N5817", "drive_core:DO-41_P10.16_Milled", "TEENSY_VIN", "+5V", rot=0,
    Note="Stops USB power feeding the 5 V rail")
C("C4", "1u", "+5V", "GND")
C("C5", "1u", "+3V3_SENS", "GND")
gap("Supply sense (each input, before its diode)")
R("R1", "100k", "+24V_IN", "SENSE_24V")
R("R2", "10k", "SENSE_24V", "GND")
C("C6", "100n", "SENSE_24V", "GND")
R("R3", "100k", "+12V_IN", "SENSE_12V")
R("R4", "22k", "SENSE_12V", "GND")
C("C7", "100n", "SENSE_12V", "GND")
gap("5 V inputs from M2, divided to 3.3 V")
R("R5", "10k", "SAFE_OK", "SAFE_OK_3V3")
R("R6", "18k", "SAFE_OK_3V3", "GND")
R("R7", "10k", "NEUTRAL", "NEUTRAL_3V3")
R("R8", "18k", "NEUTRAL_3V3", "GND")
gap("I2C pull-ups, CAN to the control box")
R("R9", "4.7k", "+3V3", "SDA")
R("R10", "4.7k", "+3V3", "SCL")
R("R11", "10k", "CAN_RS", "GND")
C("C8", "100n", "+3V3", "GND")
R("R12", "120", "CTRL_CANH", "CAN_TERM")
two("JP1", "Connector_Generic:Conn_01x02", "CAN term", "drive_core:PinHeader_1x02_Milled",
    "CAN_TERM", "CTRL_CANL", rot=0, Note="Fit a jumper to terminate the bus at this end")
two("F1", "Device:Polyfuse", "500mA", "drive_core:Polyfuse_P5_Milled", "+5V", "+5V_CTRL", MPN="Bourns MF-R050", Note="Protects the 5 V feed to the control box")
gap("Lights link")
R("R13", "1k", "LIGHTS_TX", "LIGHTS_B")
R("R14", "330", "+5V", "LIGHTS_TX_P")

# ---- right column: connectors ---------------------------------------------------------
def conn(ref, value, nets, Y, parts, lever=False):
    n = len(nets)
    X = 386.08
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, FP_ST(n) if lever else FP_SL(n, ref), X, Y,
          fields={"MPN": "WAGO 2601-11%02d" % n if lever else
                  " + ".join("Molex 70543-%04d" % (k - 1) for k in SPLIT[ref]) if ref in SPLIT else "Molex 171971-%04d" % n},
          conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - n * 1.27 - 5.08), val_at=(X + 2.54, Y + n * 1.27 + 3.81))

conn("J6", "Control box", ["+5V_CTRL", "GND", "CTRL_CANH", "CTRL_CANL"], 40.64, [4])
conn("J8", "Lights link", ["LIGHTS_TX_P", "LIGHTS_TX_N"], 68.58, [2])
# Pin order on J10-J14 follows the Teensy's pin order so the board routes on one side.
conn("J10", "To M2 Safety", ["SAFE_OK", "HEARTBEAT", "GND", "+5V", "NEUTRAL"], 91.44, [5])
conn("J11", "To M3 Sevcon", ["GND", "SDA", "SCL", "FWD", "REV", "FS1", "+3V3", "+5V"], 127.0, [8])
conn("J14", "To M3 Sevcon CAN (optional)", ["SEV_CAN_RX", "SEV_CAN_TX"], 157.48, [2])
conn("J12", "To M4 Steering", ["STEP", "DIR", "ENA", "ALARM", "INPOS", "+5V", "GND", "+3V3_B",
                               "STEER_POT", "+3V3_SENS"], 195.58, [5, 5])
# Brake motor power is on a WAGO lever block: the H-bridge on M5 is set for about 5 A, above an SL contact's 3 A.
conn("J15", "To M5 Brake power", ["VM", "GND"], 222.25, [2], lever=True)
conn("J13", "To M5 Brake", ["+5V", "BRAKE_CS", "BRAKE_POT", "BRAKE_PWM",
                            "BRAKE_DIR", "BRAKE_FAULT", "+3V3_SENS"], 248.92, [5, 2])

# ---- power flags and mounting holes ---------------------------------------------------
for i, net in enumerate(["GND", "VM", "TEENSY_VIN", "+24V_IN", "+12V_IN", "+3V3"]):
    flag(net, 25.4 + i * 15.24, 246.38)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 276.86,
          ref_at=(25.4 + i * 10.16, 271.78), val_at=(25.4 + i * 10.16, 281.94))

# ---- notes ----------------------------------------------------------------------------
text("M1 Core. Feeds: 24 V bus and 12 V house battery, each through an inline fuse, diode-ORed into VM.\n"
     "VM feeds the 5 V buck (U2, 36 V max in) and goes to M5 for the brake H-bridge.\n"
     "Teensy pins are 3.3 V only. J10-J13 are jumpers to the other modules; they become traces on the final board.",
     20.32, 15.24)
text("Sense dividers: 24 V x 10/110 = 2.18 V, 12.8 V x 22/122 = 2.31 V at the Teensy.\n"
     "Lights link: J8 drives an optocoupler LED on the lights board (about 10 mA); no shared ground.\n"
     "Serial idle is high, so set TX inverted in firmware to keep the LED off at idle.",
     215.9, 15.24)
text("U4 Rs through 10k = slope control (quieter edges; fine to 500 kbit/s).\n"
     "Teensy 0, 1 (CAN2 / Serial1) and 13, 21, 25-28, 34, 38-41 are free.", 215.9, 185.42)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A3")],
       ["title_block", ["title", Q("Drive controller: M1 Core")], ["date", Q("2026-11-11")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Teensy 4.1, supply OR and 5 V buck, control-box CAN, lights link")],
        ["comment", 2, Q("Module 1 of 5; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
