"""Generate the KiCad schematic for the Sevcon PhotoMOS input interface.

Connections are made with short wire stubs and net labels at every pin, so the
netlist is exact and readable without a hand-routed wire diagram.
"""
import sys, os, copy, math, uuid as _uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

PROJ = sys.argv[1]
NAME = "sevcon-photomos-interface"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

_ns = _uuid.UUID("6b0f3c1e-2d7a-4c55-9a8e-5e0c1b2a3d4f")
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
    path = PROJ + "/sevcon_interface.kicad_sym" if nick == "sevcon_interface" else "%s/%s.kicad_sym" % (SYMDIR, nick)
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

FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_LED = "LED_THT:LED_D3.0mm"
FP_ULN = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
FP_PM = "sevcon_interface:Panasonic_AQW21xEHA_SMD"
FP_J1 = "sevcon_interface:Molex_Micro-Fit_3.0_43650-0615_1x06_P3.00mm_Vertical_MilledPads"
FP_J2 = "sevcon_interface:Molex_Micro-Fit_3.0_43650-0815_1x08_P3.00mm_Vertical_MilledPads"
FP_MH = "MountingHole:MountingHole_3.2mm_M3"

CH = ["FWD", "REV", "FS1", "SPARE"]
SEV = {"FWD": "Sevcon pin 18", "REV": "Sevcon pin 11", "FS1": "Sevcon pin 3", "SPARE": "spare"}

# --- J1: logic connector (pin 1 at the bottom of the board) --------------------
place("J1", "Connector_Generic:Conn_01x06", "Logic in", FP_J1, 38.1, 88.9, mirror=True,
      fields={"MPN": "Molex 43650-0615", "Mate": "Molex 43645-0600 housing + 43030-0007 terminals"},
      conns={"1": "GND", "2": "IN_FWD", "3": "IN_REV", "4": "IN_FS1", "5": "IN_SPARE", "6": "+5V"},
      ref_at=(38.1, 78.74), val_at=(38.1, 101.6))

# --- U1: ULN2003A. Channels 1/3/5/7 used; 2/4/6 inputs to GND, outputs to +5V ---
place("U1", "Transistor_Array:ULN2003A", "ULN2003A", FP_ULN, 101.6, 91.44,
      fields={"MPN": "TI ULN2003ADR"},
      conns={"1": "IN_FWD", "2": "GND", "3": "IN_REV", "4": "GND", "5": "IN_FS1", "6": "GND", "7": "IN_SPARE",
             "8": "GND", "9": "+5V",
             "16": "K_FWD", "15": "+5V", "14": "K_REV", "13": "+5V", "12": "K_FS1", "11": "+5V", "10": "K_SPARE"},
      ref_at=(101.6, 73.66), val_at=(101.6, 111.76))

# --- PhotoMOS: U2 = FWD (unit 1) + REV (unit 2); U3 = FS1 + SPARE ------------------
pm = [("U2", 1, "FWD", "R1", "D1", "R5"), ("U2", 2, "REV", "R2", "D2", "R6"),
      ("U3", 1, "FS1", "R3", "D3", "R7"), ("U3", 2, "SPARE", "R4", "D4", "R8")]
y0 = 50.8
for i, (u, unit, ch, rled, dind, rind) in enumerate(pm):
    Y = y0 + i * 25.4
    X = 190.5
    pins = pins_of(need("sevcon_interface:AQW210EHA"), unit)
    a_num, k_num = ("1", "2") if unit == 1 else ("3", "4")
    o1, o2 = ("8", "7") if unit == 1 else ("6", "5")
    place(u, "sevcon_interface:AQW210EHA", "AQW210EHA", FP_PM, X, Y, unit=unit,
          fields={"MPN": "Panasonic AQW210EHA"},
          conns={k_num: "K_" + ch, o1: ch + "_A", o2: ch + "_B"},
          ref_at=(X, Y - 7.62), val_at=(X, Y + 7.62))
    # anode resistor, joined to the anode pin by a labelled wire
    ax, ay, _ = xform(*pins[a_num], X, Y)
    rx = ax - 11.43
    place(rled, "Device:R", "390", FP_R, rx, ay, rot=90, fields={"MPN": "Yageo RC1206FR-07390RL"},
          conns={"1": "+5V"}, ref_at=(rx, ay - 2.54), val_at=(rx, ay + 2.54))
    wire(rx + 3.81, ay, ax, ay, "a-" + ch)
    items.append(["label", Q("A_" + ch), ["at", rx + 3.81, ay, 0], ["fields_autoplaced", "yes"],
                  eff(justify="left bottom"), ["uuid", nextuid("lbl-a-" + ch)]])
    # indicator: +5V - 1k - LED - K_x (command indicator, lit when the ULN output is on)
    iy = Y + 10.16
    ix = 139.7
    place(rind, "Device:R", "1k", FP_R, ix, iy, rot=90, fields={"MPN": "Yageo RC1206FR-071KL"},
          conns={"1": "+5V"}, ref_at=(ix, iy - 2.54), val_at=(ix, iy + 2.54))
    wire(ix + 3.81, iy, ix + 11.43, iy, "i-" + ch)
    items.append(["label", Q("IND_" + ch), ["at", ix + 3.81, iy, 0], ["fields_autoplaced", "yes"],
                  eff(justify="left bottom"), ["uuid", nextuid("lbl-i-" + ch)]])
    place(dind, "Device:LED", "3 mm LED", FP_LED, ix + 15.24, iy, mirror=True,
          fields={"Note": "%s command indicator" % ch},
          conns={"1": "K_" + ch}, ref_at=(ix + 15.24, iy - 3.81), val_at=(ix + 15.24, iy + 3.81))

# --- J2: Sevcon-side connector, one isolated contact pair per channel ------------
j2 = {}
for i, ch in enumerate(CH):
    j2[str(2 * i + 1)] = ch + "_A"
    j2[str(2 * i + 2)] = ch + "_B"
place("J2", "Connector_Generic:Conn_01x08", "Sevcon side", FP_J2, 254.0, 88.9,
      fields={"MPN": "Molex 43650-0815", "Mate": "Molex 43645-0800 housing + 43030-0007 terminals"},
      conns=j2, ref_at=(254.0, 76.2), val_at=(254.0, 104.14))

# --- power flags ---------------------------------------------------------------
place("#FLG02", "power:PWR_FLAG", "PWR_FLAG", "", 55.88, 104.14)
wire(55.88, 104.14, 55.88, 106.68, "flaggnd")
place("#PWR91", "power:GND", "GND", "", 55.88, 106.68)

# --- mounting holes ------------------------------------------------------------
for i in range(4):
    place("H%d" % (i + 1), "Mechanical:MountingHole", "M3", FP_MH, 30.48 + i * 10.16, 165.1,
          ref_at=(30.48 + i * 10.16, 160.02), val_at=(30.48 + i * 10.16, 170.18))

# --- notes ---------------------------------------------------------------------
text("Logic side (J1): 5 V (must be 5 V) and GND from the controller. Inputs are 3.3 V or 5 V logic,\n"
     "HIGH = contact closed. Firmware: set DIR_RELAY_ACTIVE_LOW 0 and FS1_RELAY_ACTIVE_LOW 0.\n"
     "A floating or unpowered input reads as OFF (ULN2003A input resistors pull it down).", 20.32, 25.4)
text("ULN2003A channels 2, 4 and 6 are unused. Their inputs are tied to GND and their\n"
     "outputs to +5 V so the +5 V net can pass through those pads on a single-sided board.\n"
     "With the input grounded the output is off, so nothing flows.", 63.5, 128.27)
text("PhotoMOS LED current: (5.0 - 1.2 - 0.9) / 390 = 7.4 mA typ, 5.8 mA worst case.\n"
     "AQW210EH needs 3.0 mA max to turn on; Panasonic recommends 5-30 mA.", 160.02, 152.4)
text("Sevcon side (J2): each channel is an isolated dry contact, like the relay it replaces.\n"
     "x_A to the Sevcon input, x_B to B1-.  FWD: pin 18.  REV: pin 11.  FS1: pin 3.\n"
     "Contacts carry about 1.3 mA. No polarity.", 200.66, 25.4)

# ------------------------------------------------------------------ write
sch = ["kicad_sch", ["version", "20231120"], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", ROOT], ["paper", Q("A4")],
       ["title_block", ["title", Q("Sevcon input interface (PhotoMOS)")], ["date", Q("2026-10-29")],
        ["rev", Q("A")], ["company", Q("Loha Dragon base vehicle")],
        ["comment", 1, Q("Replaces the SunFounder relay module on FWD / REV / FS1 (Sevcon Gen4 634F75601)")],
        ["comment", 2, Q("Single-sided, bottom copper, sized for the Othermill")]],
       ["lib_symbols"] + list(lib_ids.values())]
sch += items + symbols
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
open(PROJ + "/%s.kicad_sch" % NAME, "w").write(dump(sch) + "\n")
print("symbols placed:", len(symbols), "items:", len(items))
