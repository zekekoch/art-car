"""Generate the KiCad schematic for the Outputs board: the Sevcon interface (from M3 rev B) and the brake
drive (from M5 rev B) on one board.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "drive-outputs-revA"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("7d1b1f42-6b0d-4e19-8a55-2d9e4b6c7f10")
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
    path = PROJ + "/outputs.kicad_sym" if nick == "outputs" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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

POWER = {"GND": "power:GND"}   # the other supplies are plain net labels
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

# ====================================================================== design
# References: 3xx parts come from M3 rev B and 5xx from M5 rev B, with their old number in the last two digits
# (R507 is M5's R7); 1 to 99 are M1's power entry and new parts; R330 to R332, C330 to C332 and U307 are the new throttle filter.
LIB = "outputs"                    # milled-board footprints, written by tools/make_fp.py
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_1206_3216Metric"
FP_JP = {"2512": ("Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder", "Yageo RC2512JK-070RL"),
         "1210": ("Resistor_SMD:R_1210_3225Metric_Pad1.30x2.65mm_HandSolder", "Yageo AC1210JR-070RL")}
FP_LED = LIB + ":LED_D3_Milled"
FP_CAN = LIB + ":CP_D10_P5_Milled"
FP_TO220 = LIB + ":TO-220-2_Milled"
FP_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
FP_SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"
ISO = "ISO_GND"                    # battery side 0 V: it is B1-, reached through Sevcon B- (J364 pin 1)
DIV = 292.1                        # the isolation line on the sheet

def flag(net, x, y):
    """PWR_FLAG on a net that is fed through passive parts or from a connector."""
    flag.n += 1
    place("#FLG%02d" % flag.n, "power:PWR_FLAG", "PWR_FLAG", "", x, y)
    connect(x, y, 270, net, "flag-%s" % net)
flag.n = 0

class Grid:
    """Two-pin parts in columns, with a heading line per group."""
    def __init__(self, cols, row0, pitch=10.16, rows=44):
        self.cols, self.row0, self.pitch, self.rows, self.c = cols, row0, pitch, rows, 0
    def heading(self, title):
        if self.c % len(self.cols):
            self.c += len(self.cols) - self.c % len(self.cols)
        text(title, self.cols[0] - 12.7, self.row0 + self.c // len(self.cols) * self.pitch - 3.81, size=1.5)
        self.c += len(self.cols)
    def two(self, ref, lib_id, value, fp, n1, n2, rot=90, **fields):
        c = self.c; self.c += 1
        X, Y = self.cols[c % len(self.cols)], self.row0 + (c // len(self.cols)) * self.pitch
        assert c // len(self.cols) < self.rows, "grid full"
        place(ref, lib_id, value, fp, X, Y, rot=rot, fields=fields, conns={"1": n1, "2": n2},
              ref_at=(X, Y - 3.81), val_at=(X, Y + 3.81))
    def R(self, ref, val, a, b, **f): self.two(ref, "Device:R", val, FP_R, a, b, **f)
    def C(self, ref, val, a, b, **f): self.two(ref, "Device:C", val, FP_C, a, b, **f)
    def JP(self, ref, a, b, note, size="2512"):
        self.two(ref, "Device:R", "0R", FP_JP[size][0], a, b, MPN=FP_JP[size][1], Note="0 ohm jumper, %s: %s" % (size, note))

def conn(ref, value, fp, X, Y, nets, mirror=False, **fields):
    h = 2.54 * len(nets) / 2
    place(ref, "Connector_Generic:Conn_01x%02d" % len(nets), value, fp, X, Y, mirror=mirror, fields=fields,
          conns={str(i + 1): n for i, n in enumerate(nets)}, ref_at=(X, Y - h - 5.08), val_at=(X, Y + h + 5.08))

# ====================================================================== the link to the Logic board
# Pin for pin with To Outputs (J2) on the Logic board. Odd pins are the Teensy's signals, even pins the supplies,
# grounds and Safety nets. The brake group is at the top and the Sevcon group at the bottom, so neither crosses the
# 1.4 mm motor and supply tracks here (agreed with the Logic board's layout, 28 December 2026). +5V goes from here to Logic.
LINK = ["THROTTLE_PWM", "SUPPLY_SENSE", "BRAKE_CS", "+5V", "BRAKE_PWM", "NEUTRAL", "BRAKE_DIR", "APPLY",
        "BRAKE_FAULT", "+5V_SAFE", "REV", "GND", "FS1", "GND", "FWD", "GND"]
place("J2", "Connector_Generic:Conn_02x08_Odd_Even", "To Logic", LIB + ":IDC_2x08_Milled", 45.72, 55.88,
      fields={"MPN": "3M N2516-6002RB", "Note": "2 x 8 box header, 16-way ribbon"},
      conns={str(i + 1): n for i, n in enumerate(LINK)}, ref_at=(45.72, 41.91), val_at=(45.72, 71.12))

# ====================================================================== power in, from M1
# J1's ground pins are the inner column's right-hand pair, next to the motor driver; the two feeds are on the left.
place("J1", "Connector_Generic:Conn_01x04", "Power in",
      "Connector_Molex:Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical", 25.4, 99.06, mirror=True,
      fields={"MPN": "Molex 0039281043", "Note": "Mini-Fit Jr. 2 x 2, 16 AWG. Each feed through its own inline 10 A fuse"},
      conns={"1": "PGND", "2": "+24V_IN", "3": "PGND", "4": "+12V_IN"}, ref_at=(25.4, 90.17), val_at=(25.4, 109.22))
conn("J533", "To actuator motor", "Connector_Molex:Molex_Mini-Fit_Jr_5566-02A_2x01_P4.20mm_Vertical", 25.4, 127.0,
     ["BRAKE_M+", "BRAKE_M-"], mirror=True, MPN="Molex 0039281023", Note="16 AWG. Pin 1 positive must retract (brake off)")
place("J365", "Connector_Generic:Conn_01x02", "Spare command", LIB + ":PinHeader_1x02_Milled", 25.4, 149.86, mirror=True,
      fields={"Note": "Optional 0.1 in header for the SPARE channel; leave off if unused"},
      conns={"1": "SPARE_IN", "2": "GND_K"}, ref_at=(25.4, 142.24), val_at=(25.4, 157.48))

A = Grid([104.14, 144.78], 30.48)
A.heading("Supply: 24 V and 12 V diode-OR into VM")
A.two("D1", "Device:D_Schottky", "MBR1045", FP_TO220, "VM", "+24V_IN", rot=0, MPN="MBR1045")
A.two("D2", "Device:D_Schottky", "MBR1045", FP_TO220, "VM", "+12V_IN", rot=0, MPN="MBR1045")
A.two("D3", "Device:D_Zener", "SMBJ33A", "Diode_SMD:D_SMB", "VM", "PGND", rot=0, MPN="SMBJ33A", Note="TVS, unidirectional")
A.two("C1", "Device:C_Polarized", "470u 50V", FP_CAN, "VM", "PGND", MPN="Panasonic ECA-1HM471")
A.two("C502", "Device:C_Polarized", "470u 50V", FP_CAN, "VM", "PGND", MPN="Panasonic ECA-1HM471", Note="Beside the driver's supply pins")
# PGND carries the motor current between Power in (J1), the capacitors and the driver. GND, the logic ground, joins it
# in one place, at the driver, so no motor current flows in the logic ground and the ground does not depend on the
# driver being plugged in.
A.JP("JP503", "PGND", "GND_S", "the one joint between motor ground and logic ground; VM passes between its pads")
A.heading("5 V for both boards, from M1 (Zeke, 28 December 2026), and the supply reading")
A.C("C2", "10u 50V", "VM", "GND_S", Note="U2 input")
A.C("C3", "10u 16V", "+5V", "GND_S", Note="U2 output")
A.R("R1", "100k", "VM", "SUPPLY_SENSE", Note="VM / 11 at the Teensy: 3.27 V at 36 V, U2's maximum input")
A.R("R2", "10k", "SUPPLY_SENSE", "GND_S")
A.heading("3.3 V for the brake side (U1) and for the throttle isolator's logic side (U3)")
A.C("C4", "1u", "+5V", "GND_R", Note="U1 input")
A.C("C5", "1u", "+3V3", "GND_R", Note="U1 output")
A.C("C6", "1u", "+5V_I", "GND_K", Note="U3 input")
A.C("C7", "1u", "+3V3_ISO", "GND_U3", Note="U3 output")
A.heading("Brake: Teensy outputs idle low, 1 k in series with each Teensy line")
A.R("R501", "10k", "BRAKE_PWM", "GND_B")
A.R("R502", "10k", "DIR_IN", "GND_B")
A.R("R514", "1k", "BRAKE_PWM", "PWM_IN", Note="Protects the Teensy if the mux side goes to 5 V")
A.R("R515", "1k", "BRAKE_DIR", "DIR_IN", Note="Protects the Teensy if the mux side goes to 5 V")
A.R("R517", "1k", "NEUTRAL", "NEUTRAL_B", Note="GND passes between its pads")
A.R("R516", "1k", "BRAKE_FAULT", "FLT_J", Note="Protects the Teensy; GND passes between its pads")
A.heading("Override from Safety: either input high takes the H-bridge away from the Teensy")
A.R("R503", "10k", "APPLY", "GND")
A.R("R504", "10k", "NEUTRAL", "GND_B")
A.two("D501", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "OVERRIDE", "APPLY", rot=0, MPN="1N4148W-TP")
A.two("D502", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "OVERRIDE", "NEUTRAL", rot=0, MPN="1N4148W-TP")
A.R("R505", "10k", "OVERRIDE", "GND")
A.R("R506", "1k", "OVERRIDE", "OVR_LED")
A.two("D503", "Device:LED", "yellow", FP_LED, "GND", "OVR_LED", rot=0, MPN="Kingbright WP710A10YD", Note="Lit while Safety holds APPLY or NEUTRAL high")
A.heading("Driver awake, current limit, fault and current sense")
A.C("C501", "0.1u", "+5V", "GND", Note="U501 supply")
A.R("R513", "1k", "+3V3", "SLP", Note="Holds the driver awake: the first md31a boards pull SLP low")
A.R("R507", "22k", "VREF", "GND_B", Note="Placeholder, about 5 A. Set after the stall-current test")
A.R("R508", "10k", "+3V3", "FLT")
A.R("R509", "1k", "+3V3", "FLT_LED")
A.two("D504", "Device:LED", "red", FP_LED, "FLT", "FLT_LED", rot=0, MPN="Kingbright WP710A10ID", Note="Lit while the driver reports a fault")
A.R("R510", "10k", "CS_RAW", "BRAKE_CS")
A.C("C503", "0.1u", "BRAKE_CS", "GND_B")

# ---- U2: 5 V. U1, U3: 3.3 V ----------------------------------------------------------------------
place("U1", "outputs:MCP1700_SOT23", "MCP1700T-3302E/TT", "Package_TO_SOT_SMD:SOT-23", 66.04, 170.18,
      fields={"MPN": "Microchip MCP1700T-3302E/TT"}, conns={"3": "+5V", "2": "+3V3", "1": "GND_R"},
      ref_at=(66.04, 162.56), val_at=(73.66, 180.34))
place("U3", "outputs:MCP1700_SOT23", "MCP1700T-3302E/TT", "Package_TO_SOT_SMD:SOT-23", 66.04, 200.66,
      fields={"MPN": "Microchip MCP1700T-3302E/TT"}, conns={"3": "+5V_I", "2": "+3V3_ISO", "1": "GND_U3"},
      ref_at=(66.04, 193.04), val_at=(73.66, 210.82))

place("U2", "outputs:TSR_1-2450", "TSR 1-2450", LIB + ":TSR-1_Milled", 66.04, 114.3, fields={"MPN": "Traco TSR 1-2450", "Note": "36 V max in, 1 A out"},
      conns={"1": "VM", "2": "GND_S", "3": "+5V"}, ref_at=(66.04, 105.41), val_at=(66.04, 123.19))

# ---- U501: 74HCT157 picks who drives the H-bridge -----------------------------------------
# Select (pin 1) is OVERRIDE. Channel 4 carries PWM and channel 3 DIR, so both outputs face the driver's logic row in its
# own order. With select high a channel passes its B input: for PWM that is +5V, so PWM is held on; for DIR it is NEUTRAL.
# Channels 1 and 2 are unused. Their inputs sit opposite the used ones and take the same nets, which brings those nets
# straight through under the chip.
place("U501", "74xx:74LS157", "74HCT157", FP_SOIC16, 208.28, 60.96, fields={"MPN": "TI SN74HCT157DR"},
      conns={"1": "OVERRIDE", "15": "GND", "16": "+5V", "8": "GND_B",
             "2": "OVERRIDE", "3": "PWM_IN", "4": None, "5": "DIR_IN", "6": "DIR_IN", "7": None,
             "11": "DIR_IN", "10": "NEUTRAL_B", "9": "DIR_DRV", "14": "PWM_IN", "13": "+5V", "12": "PWM_DRV"},
      ref_at=(201.93, 38.1), val_at=(214.63, 38.1))

# ---- U502: Pololu G2 24v13 on socket strips ------------------------------------------------
# The footprint's pads carry the names printed on the driver. 3V3 and VM are outputs this board does not use.
place("U502", "outputs:Pololu_G2_24v13", "Pololu G2 24v13", LIB + ":Pololu_G2_md31_Milled", 208.28, 134.62, fields={"MPN": "Pololu 2992"},
      conns={"VIN": "VM", "GND": "PGND", "PWM": "PWM_DRV", "DIR": "DIR_DRV", "SLP": "SLP", "VREF": "VREF", "GNDL": "GND_B",
             "3V3": None, "VM": None, "OUTA": "BRAKE_M+", "OUTB": "BRAKE_M-", "FLT": "FLT", "CS": "CS_RAW"},
      ref_at=(198.12, 113.03), val_at=(218.44, 113.03))

# ====================================================================== Sevcon switches, logic side
# ULN2003A: channels 7, 5, 3 and 1 each sink one PhotoMOS LED's cathode; the anodes are fed from +5V_SAFE, so M2, the
# neutral switch and e-stop pole 2 can all cut them. Inputs have the chip's own 2.7 k series resistor, so a floating or
# unpowered pin reads off. Channels 2, 4 and 6 are unused: inputs open (the same resistors hold them off), outputs on
# +5V_SAFE, which on one copper layer puts a +5V_SAFE pad between the cathode pads, next to the LED resistor it feeds.
# An off output on its own clamp rail carries nothing.
place("U304", "Transistor_Array:ULN2003A", "ULN2003ADR", FP_SOIC16, 208.28, 190.5, fields={"MPN": "TI ULN2003ADR"},
      conns={"7": "FWD", "5": "FS1", "3": "REV", "1": "SPARE", "2": None, "4": None, "6": None, "8": "GND_I",
             "10": "K_FWD", "12": "K_FS1", "14": "K_REV", "16": "K_SPARE",
             "15": "+5V_SAFE_I", "13": "+5V_SAFE_I", "11": "+5V_SAFE_I", "9": "+5V_SAFE_I"},
      ref_at=(203.2, 172.72), val_at=(213.36, 172.72))
L = Grid([172.72, 213.36], 220.98)
L.heading("PhotoMOS LED anodes, from +5V_SAFE")
for r_, ch in (("R320", "FWD"), ("R321", "REV"), ("R322", "FS1"), ("R323", "SPARE")):
    L.R(r_, "330", "+5V_SAFE_I", "A_" + ch)
L.C("C310", "0.1u", "+5V_SAFE_I", "GND_I")
L.C("C301", "4.7u", "+5V_I", "GND_I", Note="PS301 input")
L.C("C304", "0.1u", "+3V3_ISO", "GND_U3", Note="U301 side 1")
L.R("R334", "1k", "SPARE_IN", "SPARE", Note="Input protection; +5V_I passes between its pads")
L.R("R333", "1k", "THROTTLE_PWM", "PWM_ISO", Note="Protects the Teensy; also a bridge over the copper between its pads")
# 0 ohm jumpers: one copper layer, so these carry a net over the tracks between their pads. The far side of each has its
# own net name, or KiCad would ask for copper between the two pads. GND, GND_B (brake), GND_S (supply), GND_R (U1),
# GND_I (Sevcon side), GND_U3 (throttle isolator) and GND_K (C6, J365) are one ground in seven pieces of copper; +5V and +5V_I, +5V_SAFE and +5V_SAFE_I are the same rail.
L.JP("JP501", "GND", "GND_B", "over DIR_IN, PWM_IN, OVERRIDE and FLT_J")
L.JP("JP502", "GND_S", "GND_B", "over +5V and BRAKE_CS")
L.JP("JP504", "+5V_SAFE", "+5V_SAFE_I", "over BRAKE_FAULT and GND")
L.JP("JP505", "+5V", "+5V_I", "over +5V_SAFE_I, FWD, FS1, REV and SPARE")
L.JP("JP506", "GND_S", "GND_I", "over +5V_SAFE_I, FWD, FS1, REV and SPARE")
L.JP("JP507", "FLT", "FLT_J", "over +5V and GND")
L.JP("JP508", "GND_S", "GND_R", "over +5V, to U1", "1210")
L.JP("JP509", "GND_I", "GND_U3", "over +5V_I, to U3 and U301", "1210")
L.JP("JP510", "GND_I", "GND_K", "over +5V_I, to C6 and Spare command (J365)", "1210")

# ====================================================================== the parts that bridge the gap
# U305 = FWD (unit 2) + FS1 (unit 1); U306 = REV (unit 2) + SPARE (unit 1). LED anode 1/3, cathode 2/4, contacts 8-7 / 6-5.
# The pairing and which contact pin is which follow the board. A PhotoMOS contact has no polarity.
PM = [("U305", 2, "FWD", {"5": ISO, "6": "FWD_A"}), ("U305", 1, "FS1", {"7": "FS1_RTN", "8": "FS1_A"}),
      ("U306", 2, "REV", {"5": "REV_A", "6": ISO}), ("U306", 1, "SPARE", {"7": "SPARE_B", "8": "SPARE_A"})]
for i, (u, unit, ch, contacts) in enumerate(PM):
    Y = 45.72 + i * 22.86
    an, kn = ("1", "2") if unit == 1 else ("3", "4")
    cn = {an: "A_" + ch, kn: "K_" + ch}; cn.update(contacts)
    place(u, "outputs:AQW210EHA", "AQW210EHA", LIB + ":Panasonic_AQW21xEHA_SMD", DIV, Y, unit=unit, fields={"MPN": "Panasonic AQW210EHA"},
          conns=cn, ref_at=(DIV, Y - 7.62), val_at=(DIV, Y + 7.62))
place("PS301", "outputs:B0509S-1WR3", "NME0509SC", LIB + ":SIP-4_DCDC_Milled", DIV, 144.78,
      fields={"MPN": "Murata NME0509SC", "Note": "Mornsun B0509S-1WR3 fits the same pads"},
      conns={"2": "+5V_I", "1": "GND_I", "4": "ISO_9V", "3": ISO}, ref_at=(DIV, 135.89), val_at=(DIV, 153.67))
place("U301", "outputs:ISO7710F", "ISO7710FDR", FP_SOIC8, DIV, 177.8, fields={"MPN": "TI ISO7710FDR", "Note": "F version: output low if the input side loses power"},
      conns={"1": "+3V3_ISO", "3": "+3V3_ISO", "2": "PWM_ISO", "4": "GND_U3", "5": ISO, "6": "THR_RAW", "7": None, "8": "ISO_5V"},
      ref_at=(DIV, 167.64), val_at=(DIV, 187.96))

# ====================================================================== battery side
place("U302", "Regulator_Linear:LP2950-5.0_TO92", "LP2950-5.0", LIB + ":TO-92_Wide_Milled", 350.52, 144.78,
      fields={"MPN": "TI LP2950ACZ-5.0"}, conns={"3": "ISO_9V", "2": ISO, "1": "ISO_5V"}, ref_at=(350.52, 137.16), val_at=(360.68, 137.16))
place("U307", "Amplifier_Operational:MCP6002-xSN", "MCP6002T-I/SN", FP_SOIC8, 350.52, 177.8, unit=1, fields={"MPN": "Microchip MCP6002T-I/SN"},
      conns={"3": "THR_F2", "2": "THR_BUF", "1": "THR_BUF"}, ref_at=(350.52, 170.18), val_at=(350.52, 186.69))
place("U307", "Amplifier_Operational:MCP6002-xSN", "MCP6002T-I/SN", FP_SOIC8, 350.52, 205.74, unit=2, fields={"MPN": "Microchip MCP6002T-I/SN"},
      conns={"5": ISO, "6": "U307_B", "7": "U307_B"}, ref_at=(350.52, 198.12), val_at=(350.52, 214.63))
place("U307", "Amplifier_Operational:MCP6002-xSN", "MCP6002T-I/SN", FP_SOIC8, 381.0, 205.74, unit=3, fields={"MPN": "Microchip MCP6002T-I/SN"},
      conns={"8": "ISO_5V", "4": ISO}, ref_at=(388.62, 203.2), val_at=(393.7, 208.28))
B = Grid([424.18, 464.82], 38.1)
B.heading("Isolated supply: 9 V isolated, regulated to 5.0 V. The 5.0 V sets the throttle's scale")
B.C("C302", "4.7u", "ISO_9V", ISO)
B.two("C303", "Device:C_Polarized", "10u 50V", LIB + ":CP_D5_P2_Milled", "ISO_5V", ISO, MPN="Panasonic ECE-A1HKA100",
      Note="Must stay electrolytic: the LP2950 is not stable with a ceramic alone")
B.R("R301", "680", "ISO_9V", "PWR_LED", Note="About 10 mA: the converter's minimum load")
B.two("D301", "Device:LED", "green", FP_LED, ISO, "PWR_LED", rot=0, Note="Isolated supply is up")
B.C("C305", "0.1u", "ISO_5V", ISO, Note="U301 side 2")
B.heading("Throttle: 36 kHz PWM, two RC stages of about 1.6 kHz, buffer. Sevcon pin 19 reads 89 k to B-")
B.R("R330", "10k", "THR_RAW", "THR_F1")
B.C("C330", "0.01u", "THR_F1", ISO, Note="C0G")
B.R("R331", "100k", "THR_F1", "THR_F2")
B.C("C331", "0.001u", "THR_F2", ISO, Note="C0G")
B.C("C332", "0.1u", "ISO_5V", ISO, Note="U307 supply")
B.R("R332", "330", "THR_BUF", "THROTTLE")
B.C("C306", "0.1u", "THROTTLE", ISO)
B.R("R305", "100k", "THROTTLE", ISO, Note="0 V whenever the isolated side has no power")

SL = LIB + ":SL_1x%02d_Milled"
conn("J363", "Sevcon signals", SL % 5, 533.4, 53.34, ["THROTTLE", "REV_A", "FS1_A", "FS1_RTN", "FWD_A"], MPN="Molex 70543-0004")
conn("J366", "Spare contact (optional)", SL % 2, 533.4, 83.82, ["SPARE_A", "SPARE_B"], MPN="Molex 70543-0001")
conn("J364", "Sevcon B-", SL % 2, 533.4, 114.3, [ISO, ISO], MPN="Molex 70543-0001", Note="1 to the B- power terminal, 2 from the e-stop")

# ---- test pins, power flags, holes ----------------------------------------------------------
TPS = [("TP501", "GND"), ("TP502", "+5V"), ("TP503", "+3V3"), ("TP505", "APPLY"), ("TP506", "NEUTRAL"),
       ("TP507", "VM"), ("TP508", "PGND"), ("TP509", "BRAKE_M+"), ("TP510", "BRAKE_M-")]
for i, (ref, n_) in enumerate(TPS):
    X_, Y_ = 25.4 + (i % 5) * 12.7, 238.76 + (i // 5) * 20.32
    place(ref, "Connector:TestPoint", n_.lstrip("+"), LIB + ":TP_Pin_Milled", X_, Y_,
          fields={"MPN": "one pin of a 0.1 in breakaway header", "Note": "Test pin"}, conns={"1": n_}, ref_at=(X_, Y_ - 6.35), val_at=(X_, Y_ - 3.81))
for i, net in enumerate(["GND", "GND_B", "GND_S", "GND_R", "GND_I", "GND_K", "GND_U3", "PGND", "VM", "+5V_I", ISO]):      # +5V_SAFE_I has none: U304's parked outputs share it
    flag(net, 25.4 + i * 12.7, 287.02)
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 25.4 + i * 10.16, 312.42,
          ref_at=(25.4 + i * 10.16, 307.34), val_at=(25.4 + i * 10.16, 317.5))

items.append(["polyline", ["pts", ["xy", DIV, 25.4], ["xy", DIV, 360.68]], ["stroke", ["width", 0.5], ["type", "dash"]], ["uuid", nextuid("poly")]])
text("LOGIC AND MOTOR SIDE: GND, PGND", 180.34, 20.32, 2)
text("BATTERY SIDE: ISO_GND = B1- (traction battery negative)", DIV + 5.08, 20.32, 2)
text("Only U301, U305, U306 and PS301 cross the line.\n"
     "Sevcon signals (J363): 1 throttle, Sevcon pin 19. 2 REV, Sevcon pin 11. 3 FS1, Sevcon pin 3. 4 FS1 return, to e-stop pole 1. 5 FWD, Sevcon pin 18.\n"
     "Sevcon B- (J364): 1 to the Sevcon's B- power terminal. 2 from e-stop pole 1, the other end of the FS1 return.\n"
     "FWD and REV contacts return to ISO_GND on the board; FS1 returns only through the e-stop, to J364 pin 2.", DIV + 5.08, 238.76)
text("Brake: U501 select low, the Teensy drives PWM and DIR. Select high (APPLY or NEUTRAL from Safety): PWM is held on and DIR\n"
     "follows NEUTRAL. DIR high makes J533 pin 1 positive, so wire the actuator so that pin 1 positive RETRACTS (brake off).\n"
     "APPLY alone then extends (brake on) at the current limit set by R507: limit = (VREF - 0.05 V) / 0.04.\n"
     "Current sense is 40 mV/A + 50 mV and reads zero while PWM is low.", 160.02, 340.36)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A1")],
       ["title_block", ["title", Q("Drive controller: Outputs board")], ["date", Q("2026-12-28")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Sevcon switches and throttle, isolated, and the brake actuator drive with its power entry")],
        ["comment", 2, Q("Merges M3 rev B and M5 rev B; pairs with the Logic board; single-sided, for the Othermill")]],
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
