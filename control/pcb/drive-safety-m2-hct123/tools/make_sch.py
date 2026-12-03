"""Generate the KiCad schematic for the drive controller M2 Safety module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-safety-m2-hct123"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("5e9b2c61-7d3a-4f08-b6c4-1a8f0e2d3c47")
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

# ====================================================================== M2 Safety design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = "LED_THT:LED_D3.0mm"
FP_TO92 = "Package_TO_SOT_THT:TO-92_Inline_Wide"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
def FP_WAGO(n):
    return "TerminalBlock_WAGO:TerminalBlock_WAGO_2601-11%02d_1x%02d_P3.50mm_Horizontal" % (n, n)

def flag(net, x, y):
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
def C(ref, val, a, b, **f):   two(ref, "Device:C", val, FP_C, a, b, **f)
def LED(ref, colour, a, note): two(ref, "Device:LED", colour, FP_LED, "GND", a, rot=0, Note=note)

# ---- left: jumper from M1 -------------------------------------------------------------
M1_NETS = ["SAFE_OK", "HEARTBEAT", "GND", "+5V", "NEUTRAL"]   # same order as M1 J10 (drive-core-m1 make_sch.py)
place("J40", "Connector_Generic:Conn_01x05", "From M1 J10", FP_WAGO(5), 25.4, 71.12, mirror=True,
      fields={"MPN": "WAGO 2601-1105"},
      conns={str(i + 1): n for i, n in enumerate(M1_NETS)},
      ref_at=(25.4, 59.69), val_at=(25.4, 82.55))

# ---- U1: 74HCT123, watchdog and auto-apply timer --------------------------------------
FP_SO16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
UX = 215.9
place("U1", "74xx:74LS123", "74HCT123", FP_SO16, UX, 48.26, unit=1, fields={"MPN": "Nexperia 74HCT123D"},
      conns={"1": "GND", "2": "HEARTBEAT", "3": "+5V", "13": "WD_OK", "4": None, "14": "WD_CX", "15": "WD_RC"},
      ref_at=(UX - 6.35, 35.56), val_at=(UX + 7.62, 35.56))
place("U1", "74xx:74LS123", "74HCT123", FP_SO16, UX, 91.44, unit=2, fields={"MPN": "Nexperia 74HCT123D"},
      conns={"9": "+5V_SAFE", "10": "+5V", "11": "LOOP_B", "5": "APPLY", "12": None, "6": "AP_CX", "7": "AP_RC"},
      ref_at=(UX - 6.35, 78.74), val_at=(UX + 7.62, 78.74), hide_value=True)
place("U1", "74xx:74LS123", "74HCT123", FP_SO16, 190.5, 134.62, unit=3, fields={"MPN": "Nexperia 74HCT123D"},
      conns={"16": "+5V", "8": "GND"}, ref_at=(196.85, 132.08), val_at=(196.85, 137.16), hide_value=True)

# ---- Q1/Q2: watchdog gates the loop-fed rail ------------------------------------------
place("Q1", "Transistor_BJT:2N3904", "2N3904", FP_TO92, 215.9, 149.86,
      conns={"1": "GND", "2": "Q1_B", "3": "Q1_C"}, ref_at=(223.52, 147.32), val_at=(223.52, 152.4))
place("Q2", "Transistor_BJT:2N3906", "2N3906", FP_TO92, 233.68, 124.46,
      conns={"1": "LOOP_C", "2": "Q2_B", "3": "+5V_SAFE"}, ref_at=(241.3, 121.92), val_at=(241.3, 127.0))

# ---- two-pin parts --------------------------------------------------------------------
gap("Loop: 5 V out through the neutral switch and e-stop pole 2, back as LOOP_C")
two("F1", "Device:Polyfuse", "100mA", "", "+5V", "LOOP_A", MPN="Bourns MF-R010", Note="A shorted loop wire trips this")
R("R1", "10k", "LOOP_B", "GND")
R("R2", "10k", "LOOP_C", "GND")
R("R3", "1k", "LOOP_C", "LOOP_LED")
LED("D1", "green", "LOOP_LED", "Lit while the neutral switch and e-stop are both closed")
gap("Watchdog: WD_OK stays high while heartbeat edges keep arriving (timeout about 45 ms)")
R("R4", "10k", "HEARTBEAT", "GND")
R("R5", "100k", "+5V", "WD_RC")
C("C1", "1u", "WD_CX", "WD_RC", Note="X7R ceramic")
R("R6", "1k", "WD_OK", "WD_LED")
LED("D2", "green", "WD_LED", "Lit while the heartbeat is alive")
gap("+5V_SAFE = loop closed AND watchdog alive. Only supply for the PhotoMOS LEDs on M3")
R("R7", "4.7k", "WD_OK", "Q1_B")
R("R8", "100k", "Q1_B", "GND")
R("R9", "1k", "Q2_B", "Q1_C")
R("R10", "10k", "LOOP_C", "Q2_B")
R("R11", "4.7k", "+5V_SAFE", "GND")
R("R12", "1k", "+5V_SAFE", "SAFE_LED")
LED("D3", "green", "SAFE_LED", "Lit while +5V_SAFE is up")
R("R13", "1k", "+5V_SAFE", "SAFE_OK")
gap("Auto-apply: a fall of +5V_SAFE starts a pulse of about 3 s; neutral cancels it")
R("R14", "680k", "+5V", "AP_RC", Note="Pulse length = 0.45 x R14 x C2")
C("C2", "10u", "AP_CX", "AP_RC", Note="X7R ceramic, not electrolytic")
R("R15", "1k", "APPLY", "APPLY_LED")
LED("D4", "yellow", "APPLY_LED", "Lit during the auto-apply pulse")
R("R16", "2.2k", "NEUTRAL", "GND")
C("C3", "100n", "+5V", "GND")

# ---- right column: connectors ---------------------------------------------------------
def conn(ref, value, nets, Y):
    n = len(nets)
    X = 276.86
    place(ref, "Connector_Generic:Conn_01x%02d" % n, value, FP_WAGO(n), X, Y,
          fields={"MPN": "WAGO 2601-11%02d" % n},
          conns={str(i + 1): net for i, net in enumerate(nets)},
          ref_at=(X, Y - n * 1.27 - 5.08), val_at=(X + 2.54, Y + n * 1.27 + 3.81))

conn("J7", "Neutral switch", ["LOOP_A", "LOOP_B", "NEUTRAL"], 43.18)
conn("J9", "E-stop pole 2", ["LOOP_B", "LOOP_C"], 71.12)
conn("J41", "To M3 Sevcon", ["+5V_SAFE", "GND"], 96.52)
conn("J42", "To M5 J31", ["APPLY", "NEUTRAL", "GND"], 124.46)

# ---- power flags and mounting holes ---------------------------------------------------
for i, net in enumerate(["GND", "+5V"]):
    flag(net, 25.4 + i * 15.24, 111.76)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 185.42,
          ref_at=(25.4 + i * 10.16, 180.34), val_at=(25.4 + i * 10.16, 190.5))

# ---- notes ----------------------------------------------------------------------------
text("M2 Safety. The PhotoMOS LED current itself flows +5V > F1 > neutral switch NC > e-stop pole 2 > Q2 > +5V_SAFE,\n"
     "so opening either switch removes it with no logic in the way. Q2 conducts only while the watchdog output is high.\n"
     "J7: pin 1 switch common, pin 2 NC contact, pin 3 NO contact. No neutral switch yet: link J7 pins 1 and 2.",
     20.32, 15.24)
text("U1B fires on a fall of +5V_SAFE, and also when the\n"
     "neutral switch returns to drive while +5V_SAFE is down.\n"
     "Neutral holds its reset low: no pulse, running pulse ends.\n"
     "Nothing latches: +5V_SAFE returns when both conditions do.", 20.32, 124.46)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A4")],
       ["title_block", ["title", Q("Drive controller: M2 Safety")], ["date", Q("2026-11-11")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Heartbeat watchdog, neutral and e-stop loop, +5V_SAFE switch, brake auto-apply timer")],
        ["comment", 2, Q("Module 2 of 5; single-sided, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
