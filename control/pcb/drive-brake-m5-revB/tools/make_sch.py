"""Generate the KiCad schematic for the drive controller M5 Brake drive module.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-brake-m5-revB"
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

# ====================================================================== M5 Brake design
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
LIB = "m5_brake"                   # milled-board footprints, written by tools/make_fp.py
FP_LED = LIB + ":LED_D3_Milled"
FP_D = LIB + ":DO-35_P7.62_Milled"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
FP_WAGO2 = LIB + ":WAGO_2601_1x02_Horizontal_Milled"
# Signal connectors are Molex SL vertical headers (2.54 mm). From Core (J30) is a 4-pin and a 3-pin header in
# line, the same split as Core's To Brake (J13) in drive-core-m1/tools/make_sch.py, so one cable with a 4-pin
# and a 3-pin housing at each end runs 1:1. ref -> (pins, pins).
SPLIT = {"J30": (4, 3)}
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

COLS = [106.68, 157.48]
ROW0, PITCH, ROWS = 30.48, 10.16, 24          # A3 sheet since rev B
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
def D(ref, k, a, pitch, note):  two(ref, "Device:D", "1N4148", LIB + ":DO-35_P%s_Milled" % pitch, k, a, rot=0, MPN="1N4148", Note=note)

# ---- left: cables from Core (M1) and Safety (M2), each pin for pin with the connector it plugs into ------
# From Core (J30) mates Core's To Brake (J13); From Core power (J32) mates Core's To Brake power (J15);
# From Safety (J31) mates Safety's To Brake (J42). tools/check_nets.py compares them with those boards' netlists.
M1_NETS = ["+5V", "BRAKE_CS", "BRAKE_POT", "BRAKE_PWM", "BRAKE_DIR", "BRAKE_FAULT", "+3V3_SENS"]
place("J30", "Connector_Generic:Conn_01x07", "From Core", FP_SL(7, "J30"), 25.4, 71.12, mirror=True,
      fields={"MPN": MPN_SL(7, "J30")},
      conns={str(i + 1): n for i, n in enumerate(M1_NETS)},
      ref_at=(25.4, 58.42), val_at=(25.4, 83.82))
place("J32", "Connector_Generic:Conn_01x02", "From Core power", FP_WAGO2, 25.4, 96.52, mirror=True,
      fields={"MPN": "WAGO 2601-1102", "Note": "16 AWG"},
      conns={"1": "VM", "2": "PGND"},         # the same pin numbers as Core's To Brake power (J15)
      ref_at=(25.4, 90.17), val_at=(25.4, 102.87))
place("J31", "Connector_Generic:Conn_01x03", "From Safety", FP_SL(3), 25.4, 121.92, mirror=True,
      fields={"MPN": MPN_SL(3)},
      conns={"1": "APPLY", "2": "NEUTRAL", "3": "GND"},
      ref_at=(25.4, 113.03), val_at=(25.4, 129.54))

# ---- U1: 74HCT157 picks who drives the H-bridge ---------------------------------------
# Select (pin 1) is OVERRIDE. Channel 2 carries PWM and channel 4 DIR: on the board the PWM input then arrives
# from the top of the chip and the DIR input from the bottom, the way they leave From Core (J30). With select
# high a channel passes its B input: for PWM that is OVERRIDE itself, which is high whenever it is selected, so
# PWM is held on; for DIR it is NEUTRAL. Channels 1 and 3 are unused: channel 1's inputs sit on OVERRIDE (R5
# holds it at a valid level) and channel 3's on GND, whichever the copper passes.
place("U1", "74xx:74LS157", "74HCT157", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", 215.9, 60.96,
      fields={"MPN": "TI SN74HCT157DR"},
      conns={"1": "OVERRIDE", "15": "GND", "16": "+5V", "8": "GND",
             "2": "OVERRIDE", "3": "OVERRIDE", "4": None,
             "5": "PWM_IN", "6": "OVERRIDE", "7": "PWM_DRV",
             "11": "GND", "10": "GND", "9": None,
             "14": "DIR_IN", "13": "NEUTRAL_B", "12": "DIR_DRV"},
      ref_at=(209.55, 38.1), val_at=(222.25, 38.1))

# ---- U2: Pololu G2 24v13 on header pins -----------------------------------------------
# The footprint's pads carry the names printed on the driver. 3V3 and VM are outputs this board does not use.
# Two grounds meet only inside the driver: PGND carries the motor current between From Core power (J32), C2 and
# the driver's power-end GND pins; GND, the logic ground of everything else on the board, is the driver's
# ground holes beside VREF (GNDL). So no motor current flows in the logic ground's copper.
place("U2", "drive_brake:Pololu_G2_24v13", "Pololu G2 24v13", LIB + ":Pololu_G2_md31_Milled", 215.9, 134.62,
      fields={"MPN": "Pololu 2992"},
      conns={"VIN": "VM", "GND": "PGND", "PWM": "PWM_DRV", "DIR": "DIR_DRV", "SLP": "SLP",
             "VREF": "VREF", "GNDL": "GND", "3V3": None, "VM": None,
             "OUTA": "BRAKE_M+", "OUTB": "BRAKE_M-", "FLT": "BRAKE_FAULT", "CS": "CS_RAW"},
      ref_at=(205.74, 113.03), val_at=(226.06, 113.03))

# ---- two-pin parts --------------------------------------------------------------------
gap("Teensy outputs idle low: no drive while the Teensy resets")
R("R1", "10k", "BRAKE_PWM", "GND")
R("R2", "10k", "BRAKE_DIR", "GND")
# Rev B: 1 k in series with each Teensy output, between From Core (J30) and the mux. Rev A's mux, fitted backwards,
# put about 4.3 V on BRAKE_PWM and BRAKE_DIR and the Teensy on Core died (README, Errata). 1 k holds that fault
# to about 1 mA into the Teensy's protection diodes.
R("R14", "1k", "BRAKE_PWM", "PWM_IN", Note="Protects the Teensy if the mux side goes to 5 V")
R("R15", "1k", "BRAKE_DIR", "DIR_IN", Note="Protects the Teensy if the mux side goes to 5 V")
gap("Override from Safety: either input high takes the H-bridge away from the Teensy")
R("R3", "10k", "APPLY", "GND")
R("R4", "10k", "NEUTRAL_B", "GND")
D("D1", "OVERRIDE", "APPLY", "20.32", "Leads formed 0.8 in apart: it bridges tracks")
D("D2", "OVERRIDE", "NEUTRAL_B", "10.16", "Leads formed 0.4 in apart: it bridges tracks")
R("R5", "10k", "OVERRIDE", "GND")
R("R6", "1k", "OVERRIDE", "OVR_LED")
two("D3", "Device:LED", "yellow", FP_LED, "GND", "OVR_LED", rot=0, MPN="Kingbright WP710A10YD", Note="Lit while Safety holds APPLY or NEUTRAL high")
# 0 ohm jumpers on the copper side, in place of rev A's three wire links. JP1 carries NEUTRAL over +3V3_SENS,
# BRAKE_FAULT and GND; JP2 carries GND over PWM_DRV and CS_RAW to the ground of the filters and the pot connector (GND_S).
two("JP1", "Device:R", "0R", "Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder", "NEUTRAL", "NEUTRAL_B",
    MPN="Yageo RC2512JK-070RL", Note="0 ohm jumper, 2512: three tracks pass between its pads")
two("JP2", "Device:R", "0R", "Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder", "GND", "GND_S",
    MPN="Yageo RC2512JK-070RL", Note="0 ohm jumper, 2512: PWM_DRV and CS_RAW pass between its pads")
gap("Supply, driver awake, current limit")
C("C1", "100n", "+5V", "GND")
two("C2", "Device:C_Polarized", "470u 50V", LIB + ":CP_D10_P5_Milled", "VM", "PGND",
    MPN="Panasonic ECA-1HM471", Note="Close to the driver's VIN and GND")
R("R13", "1k", "+3V3_SENS", "SLP", Note="Holds the driver awake: the first md31a boards pull SLP low")
R("R7", "22k", "VREF", "GND", Note="Placeholder, about 5 A. Set after the stall-current test")
gap("Fault (driver pulls low) and current sense")
R("R8", "10k", "+3V3_SENS", "BRAKE_FAULT")
R("R9", "1k", "+3V3_SENS", "FLT_LED")
two("D4", "Device:LED", "red", FP_LED, "BRAKE_FAULT", "FLT_LED", rot=0, MPN="Kingbright WP710A10ID", Note="Lit while the driver reports a fault")
R("R10", "10k", "CS_RAW", "BRAKE_CS")
C("C3", "100n", "BRAKE_CS", "GND_S")
gap("Actuator position pot")
R("R11", "1k", "POT_WIPER", "BRAKE_POT")
C("C4", "100n", "BRAKE_POT", "GND_S")
R("R12", "1M", "POT_WIPER", "GND_S")

# ---- right column: the actuator's two cables ------------------------------------------
X = 276.86
place("J33", "Connector_Generic:Conn_01x02", "To actuator motor", FP_WAGO2, X, 119.38,
      fields={"MPN": "WAGO 2601-1102", "Note": "16 AWG. Pin 1 positive must retract (brake off)"},
      conns={"1": "BRAKE_M+", "2": "BRAKE_M-"},
      ref_at=(X, 113.03), val_at=(X + 2.54, 125.73))
place("J34", "Connector_Generic:Conn_01x03", "To actuator pot", FP_SL(3), X, 142.24,
      fields={"MPN": MPN_SL(3)},
      conns={"1": "+3V3_SENS", "2": "POT_WIPER", "3": "GND_S"},
      ref_at=(X, 134.62), val_at=(X + 2.54, 149.86))

# ---- test pins: one 0.1 in header pin each, capped with a 1x1 jumper-wire housing when not in use ---------
# Zeke, 15 December 2026: with the cables plugged in there was nowhere to clip a probe on rev A.
TPS = [("TP1", "GND"), ("TP2", "+5V"), ("TP3", "+3V3_SENS"), ("TP4", "BRAKE_POT"), ("TP5", "APPLY"), ("TP6", "NEUTRAL"),
       ("TP7", "VM"), ("TP8", "PGND"), ("TP9", "BRAKE_M+"), ("TP10", "BRAKE_M-")]
for i, (ref, n_) in enumerate(TPS):
    place(ref, "Connector:TestPoint", n_.lstrip("+"), LIB + ":TP_Pin_Milled", 25.4 + (i % 5) * 12.7, 170.18 + (i // 5) * 20.32,
          fields={"MPN": "one pin of a 0.1 in breakaway header", "Note": "Test pin"}, conns={"1": n_},
          ref_at=(25.4 + (i % 5) * 12.7, 163.83 + (i // 5) * 20.32), val_at=(25.4 + (i % 5) * 12.7, 166.37 + (i // 5) * 20.32))

# ---- power flags and mounting holes ---------------------------------------------------
for i, net in enumerate(["GND", "VM", "+5V", "+3V3_SENS", "PGND"]):
    flag(net, 25.4 + i * 15.24, 149.86)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 215.9,
          ref_at=(25.4 + i * 10.16, 210.82), val_at=(25.4 + i * 10.16, 220.98))

# ---- notes ----------------------------------------------------------------------------
text("M5 Brake drive. U1 select low: the Teensy drives PWM and DIR. Select high (APPLY or NEUTRAL from Safety): PWM is held on\n"
     "and DIR follows NEUTRAL. DIR high makes J33 pin 1 positive, so wire the actuator so that pin 1 positive RETRACTS (brake off).\n"
     "APPLY alone then extends (brake on) at the current limit set by R7. With J31 unwired the Teensy always has control.",
     20.32, 15.24)
text("R7 sets the current limit: about 16 A with 100k, 30 A with\n"
     "R7 left out. Check by measuring VREF: limit = (VREF - 0.05 V) / 0.04.\n"
     "Current sense is 40 mV/A + 50 mV and reads zero while PWM is low.\n"
     "R13 holds SLP high so the driver is awake on every board version.", 167.64, 15.24)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A3")],
       ["title_block", ["title", Q("Drive controller: M5 Brake drive")], ["date", Q("2026-12-15")],
        ["rev", Q("B")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Pololu G2 H-bridge for the PA-14P, hardware override mux, current limit, fault and sense")],
        ["comment", 2, Q("Module 5 of 5; single-sided, sized for the Othermill")]],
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
