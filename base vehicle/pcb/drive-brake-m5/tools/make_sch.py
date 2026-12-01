"""Generate the KiCad schematic for the drive controller M5 Brake drive module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-brake-m5"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("3c7a1f42-6b0d-4e19-8a55-2d9e4b6c7f10")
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
    path = PROJ + "/drive_brake.kicad_sym" if nick == "drive_brake" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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

# ====================================================================== M5 Brake design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = "LED_THT:LED_D3.0mm"
FP_D = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
def FP_WAGO(n):
    return "TerminalBlock_WAGO:TerminalBlock_WAGO_2601-11%02d_1x%02d_P3.50mm_Horizontal" % (n, n)

def flag(net, x, y):
    """PWR_FLAG on a net that is fed through passive parts."""
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

COLS = [106.68, 157.48]
ROW0, PITCH, ROWS = 30.48, 10.16, 17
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
def C(ref, val, a, b):   two(ref, "Device:C", val, FP_C, a, b)
def D(ref, k, a):        two(ref, "Device:D", "1N4148", FP_D, k, a, rot=0)

# ---- left: jumpers from M1 and M2 -----------------------------------------------------
M1_NETS = ["VM", "GND", "+5V", "+3V3_SENS", "BRAKE_PWM", "BRAKE_DIR", "BRAKE_FAULT", "BRAKE_CS", "BRAKE_POT"]
place("J30", "Connector_Generic:Conn_01x09", "From M1 J13", "", 25.4, 78.74, mirror=True,
      fields={"MPN": "WAGO 2601-1105 + WAGO 2601-1104"},
      conns={str(i + 1): n for i, n in enumerate(M1_NETS)},
      ref_at=(25.4, 62.23), val_at=(25.4, 95.25))
place("J31", "Connector_Generic:Conn_01x03", "From M2 Safety", FP_WAGO(3), 25.4, 121.92, mirror=True,
      fields={"MPN": "WAGO 2601-1103"},
      conns={"1": "APPLY", "2": "NEUTRAL", "3": "GND"},
      ref_at=(25.4, 113.03), val_at=(25.4, 129.54))

# ---- U1: 74HCT157 picks who drives the H-bridge ---------------------------------------
place("U1", "74xx:74LS157", "74HCT157", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", 215.9, 60.96,
      fields={"MPN": "TI SN74HCT157DR"},
      conns={"1": "OVERRIDE", "15": "GND", "16": "+5V", "8": "GND",
             "2": "BRAKE_PWM", "3": "+5V", "4": "PWM_DRV",
             "5": "BRAKE_DIR", "6": "NEUTRAL", "7": "DIR_DRV",
             "11": "GND", "10": "+5V", "9": "OVR_BUF",
             "14": "GND", "13": "GND", "12": None},
      ref_at=(209.55, 38.1), val_at=(222.25, 38.1))

# ---- U2: Pololu G2 24v13 on header pins -----------------------------------------------
place("U2", "drive_brake:Pololu_G2_24v13", "Pololu G2 24v13", "", 215.9, 134.62,
      fields={"MPN": "Pololu 2992"},
      conns={"VIN": "VM", "GND": "GND", "PWM": "PWM_DRV", "DIR": "DIR_DRV", "SLP": None,
             "VREF": "VREF", "3V3": None, "VM": None,
             "OUTA": "BRAKE_M+", "OUTB": "BRAKE_M-", "FLT": "BRAKE_FAULT", "CS": "CS_RAW"},
      ref_at=(205.74, 113.03), val_at=(226.06, 113.03))

# ---- two-pin parts --------------------------------------------------------------------
gap("Teensy outputs idle low: no drive while the Teensy resets")
R("R1", "10k", "BRAKE_PWM", "GND")
R("R2", "10k", "BRAKE_DIR", "GND")
gap("Override from M2: either input high takes the H-bridge away from the Teensy")
R("R3", "10k", "APPLY", "GND")
R("R4", "10k", "NEUTRAL", "GND")
D("D1", "OVERRIDE", "APPLY")
D("D2", "OVERRIDE", "NEUTRAL")
R("R5", "10k", "OVERRIDE", "GND")
R("R6", "1k", "OVR_BUF", "OVR_LED")
two("D3", "Device:LED", "yellow", FP_LED, "GND", "OVR_LED", rot=0, Note="Lit while an override is active")
gap("Supply and current limit")
C("C1", "100n", "+5V", "GND")
two("C2", "Device:C_Polarized", "470u 50V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "VM", "GND",
    Note="Close to the driver's VIN and GND")
R("R7", "22k", "VREF", "GND", Note="Placeholder, about 5 A. Set after the stall-current test")
gap("Fault (driver pulls low) and current sense")
R("R8", "10k", "+3V3_SENS", "BRAKE_FAULT")
R("R9", "1k", "+3V3_SENS", "FLT_LED")
two("D4", "Device:LED", "red", FP_LED, "BRAKE_FAULT", "FLT_LED", rot=0, Note="Lit while the driver reports a fault")
R("R10", "10k", "CS_RAW", "BRAKE_CS")
C("C3", "100n", "BRAKE_CS", "GND")
gap("Actuator position pot")
R("R11", "1k", "POT_WIPER", "BRAKE_POT")
C("C4", "100n", "BRAKE_POT", "GND")
R("R12", "1M", "POT_WIPER", "GND")

# ---- right column: field connector ----------------------------------------------------
def conn(ref, value, nets, Y, parts):
    n = len(nets)
    X = 276.86
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, FP_WAGO(n) if len(parts) == 1 else "", X, Y,
          fields={"MPN": " + ".join("WAGO 2601-11%02d" % p for p in parts)},
          conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - n * 1.27 - 5.08), val_at=(X + 2.54, Y + n * 1.27 + 3.81))

conn("J2", "PA-14P actuator", ["BRAKE_M+", "BRAKE_M-", "+3V3_SENS", "POT_WIPER", "GND"], 127.0, [2, 3])

# ---- power flags and mounting holes ---------------------------------------------------
for i, net in enumerate(["GND", "VM", "+5V", "+3V3_SENS"]):
    flag(net, 25.4 + i * 15.24, 149.86)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 185.42,
          ref_at=(25.4 + i * 10.16, 180.34), val_at=(25.4 + i * 10.16, 190.5))

# ---- notes ----------------------------------------------------------------------------
text("M5 Brake drive. U1 select low: the Teensy drives PWM and DIR. Select high (APPLY or NEUTRAL from M2): PWM is held on\n"
     "and DIR follows NEUTRAL. DIR high makes J2 pin 1 positive, so wire the actuator so that pin 1 positive RETRACTS (brake off).\n"
     "APPLY alone then extends (brake on) at the current limit set by R7. With J31 unwired the Teensy always has control.",
     20.32, 15.24)
text("R7 sets the current limit: about 16 A with 100k, 30 A with\n"
     "R7 left out. Check by measuring VREF: limit = (VREF - 0.05 V) / 0.04.\n"
     "Current sense is 40 mV/A + 50 mV and reads zero while PWM is low.\n"
     "U2 pads are named, not numbered: check the header order at layout.", 167.64, 15.24)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A4")],
       ["title_block", ["title", Q("Drive controller: M5 Brake drive")], ["date", Q("2026-11-11")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Pololu G2 H-bridge for the PA-14P, hardware override mux, current limit, fault and sense")],
        ["comment", 2, Q("Module 5 of 5; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
