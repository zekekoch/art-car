"""Generate the KiCad schematic for the Logic board (M1 Core + M2 Safety + M4 Steering).

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-logic-revA"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("7e0c52b1-93d4-4f6a-b1c7-5a2f6e8d3b90")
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

# KiCad 7's names for symbols that KiCad 10 keeps elsewhere; the pins are the same
KICAD7 = {"74xx:74AHCT125": "74xx:74LS125"}

def load_symbol(lib_id):
    nick, name = lib_id.split(":")
    if lib_id in KICAD7 and name not in libsyms("%s/%s.kicad_sym" % (SYMDIR, nick)):
        nick, name = KICAD7[lib_id].split(":")
    path = PROJ + "/drive_logic.kicad_sym" if nick == "drive_logic" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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
    own = lib_id.split(":")[1]
    if own != name:
        for sub in findall(emb, "symbol"):
            sub[1] = Q(sub[1].replace(name + "_", own + "_", 1))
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

def pin_types(sym, unit):
    """{number: (electrical type, name)} for the pins in this unit."""
    out = {}
    for sub in findall(sym, "symbol"):
        if int(sub[1].rsplit("_", 2)[1]) not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            out[find(p, "number")[1]] = (p[1], find(p, "name")[1])
    return out
NETLIST = []     # one entry per part: ref, value, footprint, fields, uuid, pins {number: (net or None, type, name)}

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

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumpers.py")).read())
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
    conns = {k: SPLIT.get("%s.%s" % (ref, k), n) for k, n in (conns or {}).items()}      # the far side of a jumper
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
    ptypes = pin_types(sym, unit)
    entry = [e for e in NETLIST if e["ref"] == ref]
    if not entry:
        entry = [dict(ref=ref, value=value, footprint=footprint, fields=dict(fields or {}), pins={},
                      uuid=str(_uuid.uuid5(_ns, "sym-%s-%d" % (ref, unit))))]
        NETLIST.append(entry[0])
    for num in pins:
        entry[0]["pins"][num] = ((conns or {}).get(num), ) + ptypes[num]
    assert set(conns or {}) <= set(pins), (ref, set(conns) - set(pins))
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

# ====================================================================== Logic board design
# Parts keep the numbers they have on the boards they come from: M1's as they are, M2's plus 200, M4's plus 400.
# R16 to R19, C16 and C17 are the two pot filters (from M4 and M5), R20 and JP2 up are new here.
LIB = "drive_logic"                # milled-board footprints, written by tools/make_fp.py
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
JUMPER = {"2512": ("Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder", "Yageo RC2512JK-070RL"),
          "2010": ("Resistor_SMD:R_2010_5025Metric_Pad1.40x2.65mm_HandSolder", "Yageo RC2010JK-070RL"),
          "1210": ("Resistor_SMD:R_1210_3225Metric_Pad1.30x2.65mm_HandSolder", "Yageo AC1210JR-070RL")}
FP_F = "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder"
FP_SOT = "Package_TO_SOT_SMD:SOT-23"
FP_SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
FP_LED = LIB + ":LED_D3_Milled"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
def FP_SL(n):
    return LIB + ":SL_1x%02d_Milled" % n

def flag(net, x, y):
    """PWR_FLAG on a net that is fed through passive parts or from another board."""
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

# two-pin parts go in a grid of titled groups, two blocks of columns
BLOCKS = [[106.68, 152.4], [213.36, 259.08]]
ROW0, PITCH, ROWS = 35.56, 10.16, 36
cell = [0, 0]                      # block, position in it
def gap(title, block=None):
    if block is not None:
        cell[0], cell[1] = block, 0
    cols = BLOCKS[cell[0]]
    if cell[1] % len(cols):
        cell[1] += len(cols) - cell[1] % len(cols)
    text(title, cols[0] - 25.4, ROW0 + cell[1] // len(cols) * PITCH - 3.81, size=1.5)
    cell[1] += len(cols)

def two(ref, lib_id, value, fp, n1, n2, rot=90, **fields):
    cols = BLOCKS[cell[0]]
    c = cell[1]; cell[1] += 1
    X, Y = cols[c % len(cols)], ROW0 + (c // len(cols)) * PITCH
    assert c // len(cols) < ROWS, "grid full"
    place(ref, lib_id, value, fp, X, Y, rot=rot, fields=fields, conns={"1": n1, "2": n2},
          ref_at=(X, Y - 3.81), val_at=(X, Y + 3.81))

def R(ref, val, a, b, **f):   two(ref, "Device:R", val, FP_R, a, b, **f)
def C(ref, val, a, b, **f):   two(ref, "Device:C", val, FP_C, a, b, **f)
def JP(ref, a, b, size, note):
    two(ref, "Device:R", "0R", JUMPER[size][0], a, b, MPN=JUMPER[size][1], Note="0 ohm jumper, %s: %s" % (size, note))
def LED(ref, colour, k, a, note, mpn): two(ref, "Device:LED", colour, FP_LED, k, a, rot=0, MPN=mpn, Note=note)
GREEN, RED, YELLOW = "Kingbright WP710A10GD", "Kingbright WP710A10ID", "Kingbright WP710A10YD"

# ---- U1: Teensy 4.1 -------------------------------------------------------------------
# Pins are chosen so the tracks leave in the order their parts and the link's pins lie (README, Teensy pins).
# The Teensy joins its two 3V3 pins and its three GND pins itself; the lower 3V3 pin is its own net here
# (+3V3_B, as on Core) and feeds the steering parts.
TEENSY = {  # pin name -> net (None = no connect)
    "0": None, "1": None, "2": "STEP", "3": "ENA", "4": "DIR", "5": None, "6": None, "7": None,
    "8": None, "9": "INPOS", "10": None, "11": "ALARM", "12": None,
    "24": None, "25": None, "26": None, "27": None, "28": None, "29": None,
    "30": None, "31": "FWD", "32": "FS1",
    "33": "BRAKE_PWM", "34": "BRAKE_DIR", "35": "BRAKE_FAULT", "36": "REV", "37": None,
    "38": "BRAKE_CS", "39": None, "40": None, "41": None,
    "13": "THROTTLE_PWM", "14/A0": "SUPPLY_SENSE", "15/A1": "NEUTRAL_3V3", "16/A2": "SAFE_OK_3V3", "17/A3": "HB_T",
    "18/SDA": "BRAKE_POT", "19/SCL": "STEER_POT", "20/A6": "LIGHTS_TX", "21/A7": None,
    "22": "CAN_TX", "23": "CAN_RX",
    "GND": "GND", "3V3": "+3V3", "VIN": "TEENSY_VIN",
}
# The header beside the Teensy's lower row (J21) sits straight below pads 7 to 23, so every track to it is one short run.
# Pins 9 and 11 are in use (INPOS, ALARM) and pass through it.
SPARE = ["5", "6", "7", "8", "9", "10", "11", "12", None, "24", "25", "26", "27", "28", "29", "30", None]
for name_ in SPARE:
    if name_ and TEENSY[name_] is None:
        TEENSY[name_] = "PIN_" + name_
tsym = need("drive_logic:Teensy4.1")
tconn = {}
for sub in findall(tsym, "symbol"):
    for p in findall(sub, "pin"):
        tconn[find(p, "number")[1]] = TEENSY[find(p, "name")[1]]
assert len(tconn) == 48
tconn["15"] = "+3V3_B"
UX, UY = 342.9, 106.68
place("U1", "drive_logic:Teensy4.1", "Teensy 4.1", LIB + ":Teensy41_Sockets_Milled", UX, UY,
      fields={"MPN": "PJRC TEENSY41", "Note": "On two 1x24 socket strips"},
      conns=tconn, ref_at=(UX, UY - 35.56), val_at=(UX, UY + 35.56))

# ---- U201: ATtiny84A, the watchdog. Pins as on M2 rev A, so its firmware runs unchanged ----------
place("U201", "MCU_Microchip_ATtiny:ATtiny84A-P", "ATtiny84A-PU", LIB + ":DIP-14_Milled", 342.9, 193.04,
      fields={"MPN": "Microchip ATTINY84A-PU", "Note": "In a DIP-14 socket"},
      conns={"1": "+5V", "14": "GND", "2": "FLT_DRV", "3": "HB_DRV", "4": "RESET_N", "5": "HEARTBEAT",
             "6": "APPLY", "7": "ISP_MOSI", "8": "ISP_MISO", "9": "ISP_SCK", "10": "EN",
             "11": "+5V_SAFE", "12": "LOOPB_IN", "13": "LOOPC_IN"},
      ref_at=(332.74, 168.91), val_at=(332.74, 217.17))
place("Q201", "Transistor_BJT:MMBT3904", "MMBT3904", FP_SOT, 335.28, 243.84, fields={"MPN": "MMBT3904"},
      conns={"1": "Q1_B", "2": "GND", "3": "Q1_C"}, ref_at=(342.9, 241.3), val_at=(342.9, 246.38))
place("Q202", "Transistor_BJT:MMBT3906", "MMBT3906", FP_SOT, 370.84, 243.84, fields={"MPN": "MMBT3906"},
      conns={"1": "Q2_B", "2": "LOOP_C", "3": "+5V_SAFE"}, ref_at=(378.46, 241.3), val_at=(378.46, 246.38))

# ---- U401: 74AHCT125, three gates sink the CL86T opto inputs ----------------------------
# unit -> (net on A, net on Y). STEP is on the fourth gate, whose output faces To CL86T driver (J403); the first is
# unused, its input and its enable on GND
GATES = {1: ("GND", None), 2: ("ENA", "ENA_N"), 3: ("DIR", "DIR_N"), 4: ("STEP", "STEP_N")}
PINS = {1: ("1", "2", "3"), 2: ("4", "5", "6"), 3: ("10", "9", "8"), 4: ("13", "12", "11")}
for unit, (a, y) in GATES.items():
    oe, pa, py = PINS[unit]
    Y = 287.02 + (unit - 1) * 25.4
    place("U401", "74xx:74AHCT125", "74AHCT125", FP_SO14, 342.9, Y, unit=unit,
          fields={"MPN": "TI SN74AHCT125DR"}, conns={oe: "GND", pa: a, py: y},
          ref_at=(342.9, Y - 7.62), val_at=(342.9, Y + 5.08), hide_value=unit != 1)
place("U401", "74xx:74AHCT125", "74AHCT125", FP_SO14, 381.0, 287.02, unit=5,
      fields={"MPN": "TI SN74AHCT125DR"}, conns={"14": "+5V_L", "7": "GND"},
      ref_at=(387.35, 284.48), val_at=(387.35, 289.56), hide_value=True)

# ---- left column: supplies, CAN, lights -------------------------------------------------
place("U3", "Regulator_Linear:MCP1700x-330xxTT", "MCP1700T-3302E/TT", FP_SOT, 45.72, 76.2, fields={"MPN": "Microchip MCP1700T-3302E/TT"},
      conns={"1": "GND", "3": "+5V", "2": "+3V3_SENS"}, ref_at=(33.02, 68.58), val_at=(45.72, 86.36))
place("Q1", "Transistor_BJT:MMBT3904", "MMBT3904", FP_SOT, 40.64, 109.22, fields={"MPN": "MMBT3904"},
      conns={"1": "LIGHTS_B", "2": "GND", "3": "LIGHTS_TX_N"}, ref_at=(48.26, 106.68), val_at=(48.26, 111.76))
place("U4", "Interface_CAN_LIN:SN65HVD230", "SN65HVD230D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
      45.72, 142.24, fields={"MPN": "TI SN65HVD230DR"},
      conns={"1": "CAN_TX", "2": "GND", "3": "+3V3", "4": "CAN_RXU", "5": None,
             "6": "CTRL_CANL", "7": "CTRL_CANH", "8": "CAN_RS"},
      ref_at=(33.02, 129.54), val_at=(58.42, 154.94))
place("J243", "Connector_Generic:Conn_02x03_Odd_Even", "AVR ISP", LIB + ":PinHeader_2x03_Channel", 40.64, 180.34,
      fields={"MPN": "2 x 3 breakaway header"},
      conns={"1": "MISO_J", "2": "+5V", "3": "ISP_SCK", "4": "ISP_MOSI", "5": "RESET_J", "6": "GND"},
      ref_at=(41.91, 172.72), val_at=(41.91, 187.96))

# ---- two-pin parts ------------------------------------------------------------------
gap("Supply: +5V comes over the link from the converter on the Outputs board", 0)
C("C9", "10uF 16V", "+5V", "GND", Note="Beside To Outputs (J2), where +5V arrives")
two("D4", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA", "TEENSY_VIN", "+5V_L", rot=0, MPN="SS14", Note="Stops USB power feeding the 5 V rail")
C("C6", "0.1uF", "SUPPLY_SENSE", "GND", Note="The divider (VM / 11) is on the Outputs board")
gap("Sensor 3.3 V and the two pot inputs")
C("C4", "1uF", "+5V", "GND")
C("C5", "1uF", "+3V3_SENS", "GND")
R("R16", "1k", "STEER_WIPER", "STEER_POT")
R("R17", "1M", "STEER_WIPER", "GND")
C("C16", "0.1uF", "STEER_POT", "GND")
R("R18", "1k", "ACT_WIPER", "BRAKE_POT")
R("R19", "1M", "ACT_WIPER_J", "GND")
C("C17", "0.1uF", "BRAKE_POT", "GND")
gap("CAN to the control box, lights link")
R("R11", "10k", "CAN_RS", "GND")
C("C8", "0.1uF", "+3V3", "GND")
R("R12", "120", "CTRL_CANH", "CAN_TERM")
two("JP1", "Connector_Generic:Conn_01x02", "CAN term", LIB + ":PinHeader_1x02_Milled", "CAN_TERM", "CTRL_CANL", rot=0,
    MPN="2 pins of a breakaway header", Note="Fit a jumper to terminate the bus at this end")
two("F1", "Device:Polyfuse", "0.5A", FP_F, "+5V_L", "+5V_CTRL", MPN="Bourns MF-MSMF050-2", Note="Protects the 5 V feed to the control box")
R("R13", "1k", "LIGHTS_TX", "LIGHTS_B")
R("R14", "330", "+5V_L", "LIGHTS_TX_P")
gap("Steering outputs: pull-ups hold the buffer off while the Teensy resets")
R("R401", "10k", "+3V3_B", "STEP")
R("R402", "10k", "+3V3_B", "ENA")
R("R403", "10k", "+3V3_B", "DIR")
C("C401", "0.1uF", "+5V_L", "GND")
two("F401", "Device:Polyfuse", "0.5A", FP_F, "+5V_L", "+5V_DRV", MPN="Bourns MF-MSMF050-2", Note="Protects the 5 V feed to the CL86T")
gap("Steering alarm and in-position (driver outputs pull low)")
R("R404", "4.7k", "+3V3_B", "ALARM_IN")
R("R405", "1k", "ALARM_IN", "ALARM")
C("C402", "0.1uF", "ALARM", "GND")
R("R406", "1k", "+3V3_B", "ALARM_LED")
LED("D401", "red", "ALARM_IN", "ALARM_LED", "Lit while the alarm output is low", RED)
R("R407", "4.7k", "+3V3_B", "INPOS_IN")
R("R408", "1k", "INPOS_IN", "INPOS")
C("C403", "0.1uF", "INPOS", "GND")
R("R409", "1k", "+3V3_B", "INPOS_LED")
LED("D402", "green", "INPOS_IN", "INPOS_LED", "Lit while the in-position output is low", GREEN)

gap("Loop: 5 V out through the neutral switch and e-stop pole 2, back as LOOP_C", 1)
two("F201", "Device:Polyfuse", "0.1A", FP_F, "+5V_F", "LOOP_A", MPN="Bourns MF-MSMF010-2", Note="A shorted loop wire trips this")
R("R201", "10k", "LOOP_B", "GND")
R("R202", "10k", "LOOP_C", "GND")
R("R203", "1k", "LOOP_C", "LOOP_LED")
LED("D201", "green", "GND", "LOOP_LED", "Lit while the neutral switch and e-stop are both closed", GREEN)
R("R216", "2.2k", "NEUTRAL_J", "GND")
gap("Inputs to U201")
R("R20", "1k", "HB_T", "HEARTBEAT", Note="Between a 3.3 V pin and a 5 V chip: protects the Teensy")
R("R204", "10k", "HEARTBEAT", "GND")
R("R205", "10k", "LOOP_C", "LOOPC_IN")
R("R206", "10k", "LOOP_B", "LOOPB_IN")
R("R214", "10k", "+5V", "RESET_N")
C("C203", "0.1uF", "+5V", "GND")
gap("+5V_SAFE = loop closed AND U201 enable. R208 holds it off while U201 is in reset")
R("R207", "4.7k", "EN", "Q1_B")
R("R208", "100k", "Q1_B", "GND")
R("R209", "1k", "Q2_B", "Q1_C")
R("R210", "10k", "LOOP_C", "Q2_B")
R("R211", "4.7k", "+5V_SAFE", "GND")
R("R212", "1k", "+5V_SAFE", "SAFE_LED")
LED("D203", "green", "GND", "SAFE_LED", "Lit while +5V_SAFE is up", GREEN)
R("R213", "1k", "+5V_SAFE", "SAFE_OK")
gap("5 V signals to the Teensy, divided to 3.2 V")
R("R5", "10k", "SAFE_OK", "SAFE_OK_3V3")
R("R6", "18k", "SAFE_OK_3V3", "GND")
R("R7", "10k", "NEUTRAL", "NEUTRAL_3V3")
R("R8", "18k", "NEUTRAL_3V3", "GND")
gap("Indicators driven by U201")
R("R215", "1k", "APPLY", "APPLY_LED")
LED("D204", "yellow", "GND", "APPLY_LED", "Lit during the auto-apply pulse", YELLOW)
R("R217", "1k", "HB_DRV", "HB_LED")
LED("D202", "green", "GND", "HB_LED", "Lit while the heartbeat is inside its window", GREEN)
R("R218", "1k", "FLT_DRV", "FLT_LED")
LED("D205", "red", "GND", "FLT_LED", "On: latched fault. Blinking: self-test failed", RED)
if JUMPERS:
    gap("0 ohm jumpers on the copper side, in place of wire links")
    for ref, a, b, size, note in JUMPERS:
        JP(ref, a, b, size, note)

# ---- right column: connectors ---------------------------------------------------------
def conn(ref, value, nets, Y):
    n = len(nets)
    X = 459.74
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, FP_SL(n), X, Y, fields={"MPN": "Molex 70543-%04d" % (n - 1)},
          conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - n * 1.27 - 5.08), val_at=(X + 2.54, Y + n * 1.27 + 3.81))
conn("J6", "Control box", ["+5V_CTRL", "GND", "CTRL_CANH", "CTRL_CANL"], 45.72)
conn("J8", "Lights link", ["LIGHTS_TX_P", "LIGHTS_TX_N"], 73.66)
conn("J16", "To angle pot", ["+3V3_SENS", "STEER_WIPER", "GND"], 99.06)
conn("J17", "To actuator pot", ["+3V3_SENS", "ACT_WIPER_J", "GND"], 124.46)
conn("J209", "E-stop pole 2", ["LOOP_B", "LOOP_C"], 149.86)
conn("J207", "Neutral switch", ["LOOP_A", "LOOP_B", "NEUTRAL_J"], 175.26)
# one pin per signal terminal on the CL86T, in the order printed on it: PUL+ PUL- DIR+ DIR- ENA+ ENA- PEND+ PEND- ALM+ ALM-
conn("J403", "To CL86T driver", ["+5V_DRV", "STEP_N", "+5V_DRV", "DIR_N", "+5V_DRV", "ENA_N", "INPOS_IN", "GND", "ALARM_IN", "GND"], 208.28)
place("J21", "Connector_Generic:Conn_01x17", "Spare Teensy pins", LIB + ":PinHeader_1x17_Milled", 523.24, 106.68,
      fields={"MPN": "17 pins of a 0.1 in breakaway header", "Note": "For additions. 3.3 V logic only"},
      conns={str(i + 1): ("+3V3_B" if i == 8 else "GND" if i == 16 else TEENSY[n_]) for i, n_ in enumerate(SPARE)},
      ref_at=(523.24, 81.28), val_at=(523.24, 132.08))
# The link: Teensy signals on the odd pins, supplies, grounds and the safety nets on the even ones, so no track
# has to pass between its pads on this board. The Outputs board's J2 is the same, pin for pin.
LINK = [("THROTTLE_PWM", "SUPPLY_SENSE"), ("BRAKE_CS", "+5V"), ("BRAKE_PWM", "NEUTRAL"), ("BRAKE_DIR", "APPLY"),
        ("BRAKE_FAULT", "+5V_SAFE"), ("REV", "GND"), ("FS1", "GND"), ("FWD", "GND")]
place("J2", "Connector_Generic:Conn_02x08_Odd_Even", "To Outputs", LIB + ":IDC_2x08_Milled", 459.74, 254.0,
      fields={"MPN": "3M N2516-6002RB", "Note": "2 x 8 shrouded box header"},
      conns={str(2 * i + 1 + k): n for i, row in enumerate(LINK) for k, n in enumerate(row)},
      ref_at=(461.01, 240.03), val_at=(461.01, 269.24))

# ---- test pins, power flags, mounting holes ---------------------------------------------
TPS = [("TP1", "GND"), ("TP2", "+5V")]
for i, (ref, n_) in enumerate(TPS):
    place(ref, "Connector:TestPoint", n_.lstrip("+").replace("_B", ""), LIB + ":TP_Pin_Milled", 25.4 + i * 15.24, 228.6,
          fields={"MPN": "one pin of a 0.1 in breakaway header", "Note": "Test pin"}, conns={"1": n_},
          ref_at=(25.4 + i * 15.24, 222.25), val_at=(25.4 + i * 15.24, 224.79))
for i, net in enumerate(["GND", "+5V", "TEENSY_VIN", "+5V_L", "+3V3", "GND_T", "GND_B", "+5V_M"]):
    flag(net, 25.4 + i * 10.16, 256.54)       # stays left of the two-pin parts' grid, whose wires start at x 100.33
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 281.94,
          ref_at=(25.4 + i * 10.16, 276.86), val_at=(25.4 + i * 10.16, 287.02))

text("Logic board: M1 Core, M2 Safety and M4 Steering on one board. Everything at logic level is here; what touches the traction\n"
     "battery, motor current or the 12 V and 24 V supplies is on the Outputs board, over the link (J2). That board also makes the +5V.",
     20.32, 15.24)
text("The loop is M2 rev A's: +5V > F201 > neutral switch NC > e-stop pole 2 > Q202 > +5V_SAFE, which feeds the relay LEDs on Outputs.",
     187.96, 15.24)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A2")],
       ["title_block", ["title", Q("Drive controller: Logic board")], ["date", Q("2026-12-28")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Teensy 4.1, safety loop and ATtiny watchdog, steering interface, both pot inputs, control-box CAN, lights link")],
        ["comment", 2, Q("Board 1 of 2; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))

# ------------------------------------------------------------------ netlist, straight from the generator
# tools/build.sh uses KiCad's own netlist export when the CLI can read this schematic (KiCad 8 and up). A KiCad 7
# CLI cannot, so with --netlist this script writes docs/netlist.net itself, in the same format and with the same
# net names KiCad gives: "/NAME" for a labelled net, "GND" for the power symbol, "unconnected-(REF-PIN-PadN)".
if "--netlist" in sys.argv:
    nets_out = {}
    comps_out = []
    for c in NETLIST:
        if c["ref"].startswith("#"):
            for num, (netname, ptype, pname) in c["pins"].items():
                if netname:
                    nets_out.setdefault(netname, [])
            continue
        comps_out.append(c)
        for num, (netname, ptype, pname) in sorted(c["pins"].items()):
            if netname is None:
                key = "unconnected-(%s-%s-Pad%s)" % (c["ref"], pname, num)
            else:
                key = netname if netname in POWER else "/" + netname
            nets_out.setdefault(key, []).append((c["ref"], num, ptype if netname is not None else ptype + "+no_connect", pname))
    nl = ["export", ["version", Q("E")],
          ["design", ["source", Q(NAME + ".kicad_sch")], ["tool", Q("tools/make_sch.py --netlist")]],
          ["components"] + [["comp", ["ref", Q(c["ref"])], ["value", Q(c["value"])], ["footprint", Q(c["footprint"])],
                             ["fields"] + [["field", ["name", Q(k)], Q(v)] for k, v in c["fields"].items()],
                             ["tstamps", Q(c["uuid"])]] for c in comps_out],
          ["nets"] + [["net", ["code", Q(str(i + 1))], ["name", Q(n)]] +
                      [["node", ["ref", Q(r)], ["pin", Q(p)], ["pinfunction", Q(f)], ["pintype", Q(t)]] for r, p, t, f in nodes]
                      for i, (n, nodes) in enumerate(sorted(nets_out.items())) if nodes]]
    os.makedirs(PROJ + "/docs", exist_ok=True)
    open(PROJ + "/docs/netlist.net", "w").write(dump(nl) + "\n")
    print("netlist written by the generator: %d parts, %d nets" % (len(comps_out), sum(1 for v in nets_out.values() if v)))
