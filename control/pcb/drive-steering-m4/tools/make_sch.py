"""Generate the KiCad schematic for the drive controller M4 Steering interface module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-steering-m4"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("8d2b5e30-4f9c-4e77-9ca0-7a2e3d4c5f6b")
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
    path = "%s/%s.kicad_sym" % (SYMDIR, nick)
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

# ====================================================================== M4 Steering design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
LIB = "m4_steering"                # milled-board footprints, written by tools/make_fp.py
FP_LED = LIB + ":LED_D3_Milled"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
# Signal connectors are Molex SL vertical headers (2.54 mm). From Core (J20) is two 5-pin headers in line, the
# same split as Core's Steering connector (J12) in drive-core-m1/tools/make_sch.py, so one cable with two 5-pin
# housings at each end runs 1:1. ref -> (pins, pins).
SPLIT = {"J20": (5, 5)}
def FP_SL(n, ref=None):
    if ref in SPLIT:
        return LIB + ":SL_1x%02d_Split_%d_%d_Milled" % ((n,) + SPLIT[ref])
    return LIB + ":SL_1x%02d_Milled" % n
def MPN_SL(n, ref=None):
    return " + ".join("Molex 70543-%04d" % (k - 1) for k in (SPLIT.get(ref) or (n,)))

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

COLS[:] = [106.68, 157.48]
ROWS = 16

# ---- J20: from Core (same pin order as Core's Steering connector J12, so the cable runs 1:1) ------
# Core's J12 pin 8 is its net +3V3_B, the Teensy's second 3V3 pin; here it is +3V3.
M1_NETS = ["STEP", "DIR", "ENA", "ALARM", "INPOS", "+5V", "GND", "+3V3", "STEER_POT", "+3V3_SENS"]
place("J20", "Connector_Generic:Conn_01x10", "From Core", FP_SL(10, "J20"), 25.4, 88.9, mirror=True,
      fields={"MPN": MPN_SL(10, "J20")},
      conns={str(i + 1): n for i, n in enumerate(M1_NETS)},
      ref_at=(25.4, 71.12), val_at=(25.4, 106.68))

# ---- U1: 74AHCT125, three gates sink the CL86T opto inputs ----------------------------
FP_SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
GX = 215.9
gates = [(1, {"1": "GND", "2": "STEP", "3": "STEP_N"}),
         (2, {"4": "GND", "5": "DIR", "6": "DIR_N"}),
         (3, {"10": "GND", "9": "ENA", "8": "ENA_N"}),
         (4, {"13": "+5V", "12": "GND", "11": None})]
for unit, conns in gates:
    Y = 43.18 + (unit - 1) * 25.4
    place("U1", "74xx:74AHCT125", "74AHCT125", FP_SO14, GX, Y, unit=unit,
          fields={"MPN": "TI SN74AHCT125DR"}, conns=conns,
          ref_at=(GX, Y - 7.62), val_at=(GX, Y + 5.08), hide_value=unit != 1)
place("U1", "74xx:74AHCT125", "74AHCT125", FP_SO14, 190.5, 139.7, unit=5,
      fields={"MPN": "TI SN74AHCT125DR"}, conns={"14": "+5V", "7": "GND"},
      ref_at=(196.85, 137.16), val_at=(196.85, 142.24), hide_value=True)

# ---- two-pin parts --------------------------------------------------------------------
gap("Idle state: pull-ups hold the buffer outputs off while the Teensy resets")
R("R1", "10k", "+3V3", "STEP")
R("R2", "10k", "+3V3", "DIR")
R("R3", "10k", "+3V3", "ENA")
C("C1", "100n", "+5V", "GND")
two("F1", "Device:Polyfuse", "500mA", LIB + ":Polyfuse_P5_Milled", "+5V", "+5V_DRV", MPN="Bourns MF-R050",
    Note="Protects the 5 V feed to the driver")
gap("Alarm input (driver output pulls low)")
R("R4", "4.7k", "+3V3", "ALARM_IN")
R("R5", "1k", "ALARM_IN", "ALARM")
C("C2", "100n", "ALARM", "GND")
R("R6", "1k", "+3V3", "ALARM_LED")
two("D1", "Device:LED", "red", FP_LED, "ALARM_IN", "ALARM_LED", rot=0, MPN="Kingbright WP710A10ID", Note="Lit while the alarm output is low")
gap("In-position input (driver output pulls low)")
R("R7", "4.7k", "+3V3", "INPOS_IN")
R("R8", "1k", "INPOS_IN", "INPOS")
C("C3", "100n", "INPOS", "GND")
R("R9", "1k", "+3V3", "INPOS_LED")
two("D2", "Device:LED", "green", FP_LED, "INPOS_IN", "INPOS_LED", rot=0, MPN="Kingbright WP710A10GD", Note="Lit while the in-position output is low")
gap("Steering angle pot")
R("R10", "1k", "POT_WIPER", "STEER_POT")
C("C4", "100n", "STEER_POT", "GND")
R("R11", "1M", "POT_WIPER", "GND")

# ---- right column: field connectors ---------------------------------------------------
def conn(ref, value, nets, Y):
    n = len(nets)
    X = 276.86
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, FP_SL(n, ref), X, Y,
          fields={"MPN": MPN_SL(n, ref)},
          conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - n * 1.27 - 5.08), val_at=(X + 2.54, Y + n * 1.27 + 3.81))

conn("J3", "To CL86T driver", ["+5V_DRV", "STEP_N", "DIR_N", "ENA_N", "ALARM_IN", "INPOS_IN", "GND"], 50.8)
conn("J4", "To angle pot", ["+3V3_SENS", "POT_WIPER", "GND"], 96.52)

# ---- power flags and mounting holes ---------------------------------------------------
for i, net in enumerate(["GND", "+5V", "+3V3", "+3V3_SENS"]):
    flag(net, 25.4 + i * 15.24, 139.7)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 180.34,
          ref_at=(25.4 + i * 10.16, 175.26), val_at=(25.4 + i * 10.16, 185.42))

# ---- notes ----------------------------------------------------------------------------
text("M4 Steering interface. J3 wiring at the CL86T: pin 1 to PUL+, DIR+ and ENA+ together; pins 2-4 to PUL-, DIR-, ENA-;\n"
     "pin 5 to ALM+, pin 6 to PEND+ (driver switch 8 on); pin 7 to ALM- and PEND-. Driver logic switch on 5 V.\n"
     "Outputs sink current: a LOW from the Teensy lights the driver's optocoupler. Step is active-low in firmware.",
     20.32, 15.24)
text("With the Teensy in reset, R1-R3 hold all three outputs off:\n"
     "no steps, and the driver stays enabled and holds position.\n"
     "R11 pulls an open wiper wire to 0 V so firmware can detect it.", 20.32, 154.94)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A4")],
       ["title_block", ["title", Q("Drive controller: M4 Steering interface")], ["date", Q("2026-12-03")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Step / direction / enable to the CL86T, alarm and in-position back, angle pot")],
        ["comment", 2, Q("Module 4 of 5; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
