"""Partial breadboard layout for M1 Core on a standard 830-point board.

Checks the placement against docs/netlist.net, then writes docs/breadboard.svg
and docs/breadboard.md. Usage: python3 tools/make_breadboard.py <project dir>

Board model: rows 1-63 along the length. Each row has two 5-hole strips,
a-e (top half) and f-j (bottom half). Rails: T+ T- above row a, B+ B- below row j.
Here T+ is +5V, B+ is +3V3 (they must NOT be joined), T- and B- are GND.

Left off the breadboard: the 24 V / 12 V input stage (D1 D2 D3 C1 C2), the
5 V converter U2 and C3. A 5 V bench supply on the top + rail stands in for U2.
"""
import sys, os, re
P = sys.argv[1]

# ---------------------------------------------------------------- placement
# two-lead parts: ref, value, hole of pin 1, hole of pin 2 (pin numbers as in the schematic)
PARTS = [
    ("D4", "1N5817", "a1", "T+1"),          # pin 1 cathode (stripe) to VIN
    ("R9", "4.7k", "a3", "a9"),
    ("R10", "4.7k", "b3", "b8"),
    ("R8", "18k", "a24", "T-24"),
    ("R7", "10k", "b27", "b24"),
    ("R14", "330", "T+37", "a37"),
    ("C5", "1u", "a41", "T-41"),
    ("C4", "1u", "T+33", "T-33"),
    ("R2", "10k", "a45", "T-45"),
    ("C6", "100n", "b45", "T-44"),
    ("R1", "100k", "c48", "c45"),
    ("R4", "22k", "a50", "T-50"),
    ("C7", "100n", "b50", "T-49"),
    ("R3", "100k", "c53", "c50"),
    ("C8", "100n", "a57", "T-57"),
    ("F1", "500mA", "T+61", "a61"),
    ("R6", "18k", "j24", "B-24"),
    ("R5", "10k", "i26", "i24"),
    ("R13", "1k", "i30", "i33"),
    ("R11", "10k", "j59", "B-59"),
    ("R12", "120", "i58", "i61"),
]
# U1 Teensy 4.1, USB end at row 1. Schematic pins 1-24 (GND, 0-12, 3V3, 24-32) in h1-h24;
# pins 48 down to 25 (VIN, GND, 3V3, 23-13, GND, 41-33) in d1-d24.
TEENSY = {str(k): "h%d" % k for k in range(1, 25)}
TEENSY.update({str(k): "d%d" % (49 - k) for k in range(25, 49)})
TOPNAME = ["VIN", "G", "3V", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13", "G", "41", "40", "39", "38", "37", "36", "35", "34", "33"]
BOTNAME = ["G"] + [str(i) for i in range(13)] + ["3V"] + [str(i) for i in range(24, 33)]
INTERNAL = [("1", "34", "47"), ("15", "46")]          # pins joined inside the Teensy
# U4 SN65HVD230 on a SOIC-8 to DIP adapter, pin 1 toward row 63
ADAPTER = {"1": "e59", "2": "e58", "3": "e57", "4": "e56", "5": "f56", "6": "f57", "7": "f58", "8": "f59"}
# TO-92 parts: ref, value, pins, pin names, which way the flat face points
TO92 = [("Q1", "2N3904", {"1": "g32", "2": "g33", "3": "g34"}, "EBC"),
        ("U3", "MCP1700", {"1": "c39", "2": "c40", "3": "c41"}, "GIO")]
# jumper wires: from, to, colour, what, route
WIRES = [
    ("a2", "T-2", "black", "Teensy GND (top side) to GND", None),
    ("j1", "B-1", "black", "Teensy GND (bottom side) to GND", None),
    ("j15", "B+15", "orange", "Teensy 3.3 V out to the bottom + rail", None),
    ("T-63", "B-63", "black", "Join the two GND rails", None),
    ("c10", "d45", "blue", "24 V sense divider to pin 17 (A3)", ("over", 135)),
    ("c7", "d50", "blue", "12 V sense divider to pin 20 (A6)", ("over", 170)),
    ("c4", "c56", "green", "Pin 23 (CAN RX) to transceiver pin 4", ("over", 210)),
    ("c5", "c59", "orange", "Pin 22 (CAN TX) to transceiver pin 1", ("over", 245)),
    ("a39", "T-39", "black", "MCP1700 GND", None),
    ("a40", "T+40", "red", "MCP1700 input from +5V", None),
    ("a58", "T-58", "black", "Transceiver GND", None),
    ("B+54", "b57", "orange", "3.3 V to the transceiver", ("via", "b54", "b54")),
    ("j21", "j30", "white", "Pin 29 to the lights transistor's resistor", ("under", 26)),
    ("j32", "B-32", "black", "2N3904 emitter to GND", None),
]
LINKS = [("g61", "g57", "CAN terminator link (JP1). Fit it when this board is at the end of the CAN cable")]
# off-board wires: hole, net, what it goes to
TERMS = [
    ("T+5", "+5V", "5 V bench supply + (stands in for the TSR 1-2450); also M2 marker 1"),
    ("T-6", "GND", "bench supply -; also M2 marker 2"),
    ("j20", "HEARTBEAT", "M2 marker 3 (Teensy pin 28 out)"),
    ("j26", "SAFE_OK", "M2 marker 4 (5 V signal in)"),
    ("a27", "NEUTRAL", "M2 marker 5 (5 V signal in)"),
    ("a48", "+24V_IN", "test point: bench supply up to 30 V"),
    ("a53", "+12V_IN", "test point: bench supply up to 15 V"),
    ("c9", "SDA", "M3 J50 pin 4"),
    ("c8", "SCL", "M3 J50 pin 5"),
    ("b41", "+3V3_SENS", "pot supply for M4 and M5"),
    ("c37", "LIGHTS_TX_P", "lights board J8 pin 1"),
    ("j34", "LIGHTS_TX_N", "lights board J8 pin 2"),
    ("j58", "CTRL_CANH", "control box J6 pin 3"),
    ("j57", "CTRL_CANL", "control box J6 pin 4"),
    ("c61", "+5V_CTRL", "control box J6 pin 1 (fused 5 V)"),
]
RAILNAME = {"T+": "+5V", "T-": "GND", "B+": "+3V3", "B-": "GND"}
# value labels: where they sit relative to the part
LEFT = ("C6", "C7", "R8", "C8", "D4")
BELOW = ("R10", "R7")

# ---------------------------------------------------------------- connectivity
def strip(h):
    if h[0] in "TB":
        return h[:2]
    return ("top" if h[0] in "abcde" else "bot", int(h[1:]))

parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(a, b):
    parent[find(a)] = find(b)

used = {}
def take(h, who):
    assert h not in used or h[0] in "TB", "hole %s used by %s and %s" % (h, used[h], who)
    if h[0] not in "TB":
        r = int(h[1:]); assert 1 <= r <= 63 and h[0] in "abcdefghij", h
    used[h] = who

pinhole = {}
for ref, val, h1, h2 in PARTS:
    take(h1, ref); take(h2, ref)
    pinhole[(ref, "1")] = h1; pinhole[(ref, "2")] = h2
for n, h in TEENSY.items():
    take(h, "U1"); pinhole[("U1", n)] = h
for r in range(1, 25):                      # holes hidden under the Teensy
    for c in "efg":
        take("%s%d" % (c, r), "under U1")
for n, h in ADAPTER.items():
    take(h, "U4"); pinhole[("U4", n)] = h
for ref, val, pins, names in TO92:
    for n, h in pins.items():
        take(h, ref); pinhole[(ref, n)] = h
for a, b, col, what, route in WIRES:
    take(a, "wire"); take(b, "wire"); union(strip(a), strip(b))
for h, net, what in TERMS:
    take(h, "term " + net)
for a, b, what in LINKS:
    take(a, "link"); take(b, "link")

# schematic netlist restricted to the pins that are on the breadboard
t = open(P + "/docs/netlist.net").read()
t = t[t.find("(nets"):]
sch, omitted = {}, set()
for blk in t.split("(net\n")[1:]:
    name = re.search(r'\(name "([^"]+)"', blk).group(1).lstrip("/")
    nodes = set(re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk))
    omitted |= {n[0] for n in nodes if n not in pinhole}
    nodes = {n for n in nodes if n in pinhole}
    if name == "+3V3_B":                    # the Teensy's second 3V3 pin; the same rail on the breadboard
        name = "+3V3"
    if nodes:
        sch[name] = sch.get(name, set()) | nodes

for grp in INTERNAL:                        # GND and 3V3 pins are joined on the Teensy itself
    for g in grp[1:]:
        union(strip(pinhole[("U1", grp[0])]), strip(pinhole[("U1", g)]))

errors = []
node_net = {}
for name, nodes in sch.items():
    roots = {find(strip(pinhole[n])) for n in nodes}
    if len(roots) != 1:
        errors.append("net %s is split on the breadboard: %s" % (name, sorted(nodes)))
    r = roots.pop()
    if r in node_net:
        errors.append("nets %s and %s are shorted" % (name, node_net[r]))
    node_net[r] = name
missing = set(pinhole) - {n for ns in sch.values() for n in ns}
if missing:
    errors.append("pins not in the netlist: %s" % sorted(missing))
for h, net, what in TERMS:
    if node_net.get(find(strip(h))) != net:
        errors.append("terminal %s at %s lands on %s" % (net, h, node_net.get(find(strip(h)))))
for a, b, what in LINKS:
    got = {node_net.get(find(strip(a))), node_net.get(find(strip(b)))}
    if got != {"CAN_TERM", "CTRL_CANL"}:
        errors.append("link %s-%s joins %s" % (a, b, got))
if errors:
    print("\n".join(errors)); sys.exit(1)
real = [n for n in sch if not n.startswith("unconnected")]
print("placement matches the schematic: %d nets, %d pins; parts left off: %s"
      % (len(real), len(pinhole), " ".join(sorted(r for r in omitted if r[0] not in "JH"))))

# ---------------------------------------------------------------- drawing
S = 13.0
X0, YT = 60, 250
ROWY = {"T+": YT, "T-": YT + S}
for i, c in enumerate("abcde"):
    ROWY[c] = YT + 3.2 * S + i * S
for i, c in enumerate("fghij"):
    ROWY[c] = ROWY["e"] + 3 * S + i * S
ROWY["B+"] = ROWY["j"] + 2.2 * S
ROWY["B-"] = ROWY["B+"] + S
W = X0 * 2 + 62 * S
H = ROWY["B-"] + 345

def xy(h):
    if h[0] in "TB":
        return X0 + (int(h[2:]) - 1) * S, ROWY[h[:2]]
    return X0 + (int(h[1:]) - 1) * S, ROWY[h[0]]

o = []
A = o.append
A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="-apple-system, Helvetica, Arial, sans-serif">' % (W, H))
A('<title>M1 Core breadboard layout</title>')
A('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
A('<text x="20" y="26" font-size="16" font-weight="600" fill="#222">M1 Core (Teensy 4.1) on an 830-point breadboard: logic side only</text>')
A('<text x="20" y="44" font-size="11.5" fill="#555">Top + rail is 5 V, bottom + rail is 3.3 V: never join them. Numbered orange dots are wires that leave the board. The 24 V input stage and the 5 V converter are left off.</text>')
A('<rect x="%g" y="%g" width="%g" height="%g" rx="8" fill="#f4f1e8" stroke="#b9b4a3"/>' % (X0 - 22, YT - 16, 62 * S + 44, ROWY["B-"] - YT + 32))
A('<rect x="%g" y="%g" width="%g" height="%g" fill="#e6e1d2"/>' % (X0 - 22, ROWY["e"] + S * 0.9, 62 * S + 44, S * 1.2))
RCOL = {"T+": "#c0392b", "T-": "#2c5aa0", "B+": "#d35400", "B-": "#2c5aa0"}
for rail in ("T+", "T-", "B+", "B-"):
    col = RCOL[rail]
    y = ROWY[rail] + (-7 if rail[1] == "+" else 7)
    A('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="1"/>' % (X0 - 6, y, X0 + 62 * S + 6, y, col))
    A('<text x="%g" y="%g" font-size="10" fill="%s" text-anchor="end" font-weight="600">%s</text>' % (X0 - 26, ROWY[rail] + 3.5, col, RAILNAME[rail]))
    for r in range(1, 64):
        if (r - 1) % 6 != 5:
            A('<circle cx="%g" cy="%g" r="1.6" fill="#8d8878"/>' % (X0 + (r - 1) * S, ROWY[rail]))
for c in "abcdefghij":
    A('<text x="%g" y="%g" font-size="9" fill="#777" text-anchor="end">%s</text>' % (X0 - 10, ROWY[c] + 3, c))
    for r in range(1, 64):
        A('<circle cx="%g" cy="%g" r="1.6" fill="#8d8878"/>' % (X0 + (r - 1) * S, ROWY[c]))
for r in range(1, 64):
    five = r == 1 or r % 5 == 0
    for y in (YT - 21, ROWY["B-"] + 28) + (() if r <= 24 else (ROWY["e"] + 1.5 * S + 3,)):
        A('<text x="%g" y="%g" font-size="%g" fill="%s" text-anchor="middle"%s>%d</text>'
          % (X0 + (r - 1) * S, y, 8.5 if five else 7.5, "#333" if five else "#888", ' font-weight="600"' if five else "", r))

def lab(x, y, s, size=9, anchor="middle", fill="#111", bold=False):
    # Illustrator ignores paint-order, so the halo is a separate copy of the text drawn underneath
    w = ' font-weight="600"' if bold else ""
    A('<text x="%g" y="%g" font-size="%g" text-anchor="%s" fill="#f4f1e8" stroke="#f4f1e8" stroke-width="2.5" stroke-linejoin="round"%s>%s</text>'
      % (x, y, size, anchor, w, s))
    A('<text x="%g" y="%g" font-size="%g" text-anchor="%s" fill="%s"%s>%s</text>' % (x, y, size, anchor, fill, w, s))

# Teensy
x1, y1 = xy("d1"); x2, y2 = xy("h24")
A('<rect x="%g" y="%g" width="%g" height="%g" rx="3" fill="#1e7a46" stroke="#0f4a2a"/>' % (x1 - 7, y1 - 7, x2 - x1 + 14, y2 - y1 + 14))
A('<rect x="%g" y="%g" width="16" height="%g" rx="2" fill="#c8c8c8" stroke="#777"/>' % (x1 - 18, (y1 + y2) / 2 - 12, 24))
A('<text x="%g" y="%g" font-size="7" fill="#444" text-anchor="middle">USB</text>' % (x1 - 10, (y1 + y2) / 2 + 2.5))
A('<text x="%g" y="%g" font-size="13" fill="#fff" text-anchor="middle" font-weight="600">Teensy 4.1</text>' % ((x1 + x2) / 2, (y1 + y2) / 2 + 4))
for i in range(24):
    for row, names, dy in (("d", TOPNAME, 12), ("h", BOTNAME, -8)):
        x, y = xy("%s%d" % (row, i + 1))
        A('<circle cx="%g" cy="%g" r="2.6" fill="#e6c200"/>' % (x, y))
        A('<text x="%g" y="%g" font-size="6.3" fill="#d8f5e3" text-anchor="middle">%s</text>' % (x, y + dy, names[i]))

# SOIC adapter
x1, y1 = xy("e56"); x2, y2 = xy("f59")
A('<rect x="%g" y="%g" width="%g" height="%g" rx="2" fill="#6c3483" stroke="#3d1d4d"/>' % (x1 - 6, y1 - 5, x2 - x1 + 12, y2 - y1 + 10))
A('<rect x="%g" y="%g" width="%g" height="%g" fill="#222"/>' % ((x1 + x2) / 2 - 9, (y1 + y2) / 2 - 7, 18, 14))
for n, h in ADAPTER.items():
    x, y = xy(h)
    A('<circle cx="%g" cy="%g" r="2.6" fill="#ddd"/>' % (x, y))
A('<text x="%g" y="%g" font-size="7" fill="#fff" text-anchor="middle">1</text>' % (xy("e59")[0], y1 + 12))
lab(xy("f53")[0] + 4, xy("g53")[1] + 3, "SN65HVD230 on a SOIC-8 adapter", size=8.5, anchor="end")

COL = {"red": "#c0392b", "black": "#222222", "orange": "#e67e22", "blue": "#2471a3", "green": "#1e8449", "yellow": "#d4ac0d", "white": "#9aa0a6"}
for a, b, col, what, route in WIRES:
    (xa, ya), (xb, yb) = xy(a), xy(b)
    st = 'fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"' % COL[col]
    if route is None:
        A('<line x1="%g" y1="%g" x2="%g" y2="%g" %s/>' % (xa, ya, xb, yb, st))
    elif route[0] == "over":
        cy = YT - route[1]
        A('<path d="M%g %g C%g %g %g %g %g %g" %s/>' % (xa, ya, xa, cy, xb, cy, xb, yb, st))
    elif route[0] == "under":
        cy = ya + route[1]
        A('<path d="M%g %g C%g %g %g %g %g %g" %s/>' % (xa, ya, xa + S, cy, xb - S, cy, xb, yb, st))
    else:
        (c1x, c1y), (c2x, c2y) = xy(route[1]), xy(route[2])
        A('<path d="M%g %g C%g %g %g %g %g %g" %s/>' % (xa, ya, c1x, c1y, c2x, c2y, xb, yb, st))
for a, b, what in LINKS:
    (xa, ya), (xb, yb) = xy(a), xy(b)
    A('<path d="M%g %g Q%g %g %g %g" fill="none" stroke="#8e44ad" stroke-width="2.6" stroke-dasharray="5 3" stroke-linecap="round"/>'
      % (xa, ya, (xa + xb) / 2, ya + 9, xb, yb))

LEDCOL = {"green": "#27ae60", "yellow": "#f1c40f", "red": "#e74c3c"}
for ref, val, h1, h2 in PARTS:
    (xa, ya), (xb, yb) = xy(h1), xy(h2)
    mx, my = (xa + xb) / 2, (ya + yb) / 2
    A('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#7f8c8d" stroke-width="1.6"/>' % (xa, ya, xb, yb))
    A('<circle cx="%g" cy="%g" r="2.2" fill="#555"/><circle cx="%g" cy="%g" r="2.2" fill="#555"/>' % (xa, ya, xb, yb))
    horiz = abs(xa - xb) > abs(ya - yb)
    if ref[0] == "R":
        w, h = (min(22, abs(xa - xb) - 4), 7) if horiz else (7, min(20, abs(ya - yb) - 4))
        A('<rect x="%g" y="%g" width="%g" height="%g" rx="2" fill="#d9b382" stroke="#8a6d3b"/>' % (mx - w / 2, my - h / 2, w, h))
    elif ref[0] == "C":
        A('<ellipse cx="%g" cy="%g" rx="5.5" ry="5" fill="#e0a030" stroke="#8a6d3b"/>' % (mx, my))
    elif ref[0] == "F":
        A('<ellipse cx="%g" cy="%g" rx="6" ry="7" fill="#f0d040" stroke="#8a6d3b"/>' % (mx, my))
    elif val in LEDCOL:
        A('<circle cx="%g" cy="%g" r="6" fill="%s" stroke="#555"/>' % (mx, my, LEDCOL[val]))
        A('<text x="%g" y="%g" font-size="8" fill="#111" text-anchor="middle">+</text>' % (xb + 7, yb + 3))
    else:                                            # plain diode: stripe at pin 1 (cathode)
        A('<rect x="%g" y="%g" width="8" height="18" rx="1.5" fill="#222"/>' % (mx - 4, my - 9))
        A('<rect x="%g" y="%g" width="8" height="3.5" fill="#ccc"/>' % (mx - 4, (my + 6) if ya > yb else (my - 9)))
    if val in LEDCOL:
        pass
    elif not horiz:
        if ref in LEFT:
            lab(mx - 9, my + 3, val, size=8.5, anchor="end")
        else:
            lab(mx + 9, my + 3, val, size=8.5, anchor="start")
    elif ref in BELOW:
        lab(mx, my + 14, val)
    else:
        lab(mx, my - 6, val)

for ref, val, pins, names in TO92:
    xa, y = xy(pins["1"]); xc, _ = xy(pins["3"])
    A('<path d="M%g %g A%g %g 0 0 1 %g %g Z" fill="#333"/>' % (xa - 5, y + 5, (xc - xa) / 2 + 5, 13, xc + 5, y + 5))
    for n, nm in zip("123", names):
        x, _ = xy(pins[n])
        A('<text x="%g" y="%g" font-size="7.5" fill="#fff" text-anchor="middle">%s</text>' % (x, y + 3, nm))
    if ref == "Q1":
        lab(xc + 11, y + 1, val, anchor="start")
    else:
        lab((xa + xc) / 2, y + 17, val)

for i, (h, net, what) in enumerate(TERMS):
    x, y = xy(h)
    A('<circle cx="%g" cy="%g" r="6" fill="#d35400" stroke="#fff" stroke-width="1"/>' % (x, y))
    A('<text x="%g" y="%g" font-size="8" fill="#fff" text-anchor="middle" font-weight="600">%d</text>' % (x, y + 3, i + 1))
    lx, ly = 20 + (i % 2) * 440, ROWY["B-"] + 84 + (i // 2) * 18
    A('<circle cx="%g" cy="%g" r="6" fill="#d35400"/>' % (lx + 6, ly - 4))
    A('<text x="%g" y="%g" font-size="8" fill="#fff" text-anchor="middle" font-weight="600">%d</text>' % (lx + 6, ly - 1, i + 1))
    where = h if h[0] not in "TB" else ("top %s rail" % RAILNAME[h[:2]])
    A('<text x="%g" y="%g" font-size="11" fill="#333"><tspan font-weight="600">%s</tspan> (%s): %s</text>' % (lx + 18, ly, net, where, what))

ly = ROWY["B-"] + 248
A('<line x1="20" y1="%g" x2="44" y2="%g" stroke="#8e44ad" stroke-width="2.6" stroke-dasharray="5 3"/>' % (ly, ly))
for k, s in enumerate((
    "Purple dashed: CAN terminator link (g61-g57). Fit it only when this is the last node on the CAN cable.",
    "1N5817: stripe toward row a. 2N3904 and MCP1700: flat face toward row j.",
    "Teensy pin numbers are printed inside its outline. Holes a-c (top) and i-j (bottom) beside each pin are free for probing.",
    "SAFE_OK and NEUTRAL arrive at 5 V and must go through their resistor pairs: no Teensy 4.1 pin tolerates 5 V.",
    "References (R1, C4 ...) and every hole are in breadboard.md.",
)):
    A('<text x="50" y="%g" font-size="11" fill="#333">%s</text>' % (ly + 4 + 18 * k, s))
A('</svg>')
open(P + "/docs/breadboard.svg", "w").write("\n".join(o) + "\n")

# ---------------------------------------------------------------- tables
def rail(h):
    if h[0] in "TB":
        return "%s %s rail" % ("top" if h[0] == "T" else "bottom", RAILNAME[h[:2]])
    return h
KIND = {"R": "resistor", "C": "capacitor", "F": "resettable fuse"}
def kind(ref, val):
    return "LED" if val in LEDCOL else "diode" if ref[0] == "D" else KIND[ref[0]]
m = ["| Part | Value | Lead 1 | Lead 2 | Note |\n|---|---|---|---|---|",
     "| U1 | Teensy 4.1 on header pins | GND pin in h1 | VIN pin in d1 | USB end at row 1; covers rows 1-24, pins in rows d and h |",
     "| U4 | SN65HVD230 on a SOIC-8 adapter | pin 1 in e59 | pin 8 in f59 | Pin 1 toward row 63; covers rows 56-59 |"]
for ref, val, pins, names in TO92:
    m.append("| %s | %s | %s | | Flat face toward row j |" % (ref, val, ", ".join("%s %s" % (nm, pins[n]) for n, nm in zip("123", names))))
for ref, val, h1, h2 in sorted(PARTS, key=lambda p: (p[0][0], int(p[0][1:]))):
    note = ""
    if val in LEDCOL: note = "Lead 1 is the short lead (cathode)"
    elif ref == "D4": note = "Lead 1 is the striped end (cathode)"
    elif ref in ("C4", "C5"): note = "Ceramic; if you use an electrolytic, + goes to lead 1"
    elif ref == "F1": note = "MF-R050 (the schematic's MF-RG500 is the wrong part)"
    m.append("| %s | %s %s | %s | %s | %s |" % (ref, val, kind(ref, val), rail(h1), rail(h2), note))
w = ["| From | To | Colour | Purpose |\n|---|---|---|---|"]
for a, b, col, what, route in WIRES:
    w.append("| %s | %s | %s | %s |" % (rail(a), rail(b), col, what))
for a, b, what in LINKS:
    w.append("| %s | %s | any | %s |" % (a, b, what))
tm = ["| # | Hole | Signal | Goes to |\n|---|---|---|---|"]
for i, (h, net, what) in enumerate(TERMS):
    tm.append("| %d | %s | %s | %s |" % (i + 1, rail(h), net, what))

entries = {}
def note(h, what):
    entries.setdefault(strip(h), []).append((h, what))
for ref, val, h1, h2 in PARTS:
    e1, e2 = (" short lead", " long lead") if val in LEDCOL else (" striped end", " plain end") if ref == "D4" else ("", "")
    note(h1, "%s %s (%s)%s, other end in %s" % (val, kind(ref, val), ref, e1, rail(h2)))
    note(h2, "%s %s (%s)%s, other end in %s" % (val, kind(ref, val), ref, e2, rail(h1)))
for n, h in TEENSY.items():
    r = int(h[1:])
    note(h, "Teensy pin %s" % (TOPNAME if h[0] == "d" else BOTNAME)[r - 1].replace("G", "GND").replace("3V", "3.3V"))
UPIN = {"1": "D (transmit in)", "2": "GND", "3": "VCC", "4": "R (receive out)", "5": "Vref (unused)", "6": "CANL", "7": "CANH", "8": "Rs"}
for n, h in ADAPTER.items():
    note(h, "transceiver pin %s: %s" % (n, UPIN[n]))
TPIN = {"Q1": ("emitter", "base", "collector"), "U3": ("GND", "input", "output")}
for ref, val, pins, names in TO92:
    for n, h in pins.items():
        note(h, "%s %s" % (val, TPIN[ref][int(n) - 1]))
for a, b, col, what, route in WIRES:
    note(a, "%s jumper to %s" % (col, rail(b))); note(b, "%s jumper to %s" % (col, rail(a)))
for a, b, what in LINKS:
    note(a, "CAN terminator link, other end in %s" % b); note(b, "CAN terminator link, other end in %s" % a)
for i, (h, net, what) in enumerate(TERMS):
    note(h, "wire off the board, marker %d: %s" % (i + 1, what))
rows = ["| Strip | Signal on it | What is plugged in |\n|---|---|---|"]
for s in sorted((s for s in entries if not isinstance(s, str)), key=lambda s: (s[1], 0 if s[0] == "top" else 1)):
    net = node_net.get(find(s), "not connected")
    if net.startswith("unconnected"):
        net = "spare Teensy pin"
    items = "<br>".join("**%s** %s" % (h, x) for h, x in sorted(entries[s]))
    if len(entries[s]) == 1 and entries[s][0][1].startswith("Teensy pin") and net == "spare Teensy pin":
        continue
    rows.append("| row %d, %s | %s | %s |" % (s[1], "a-e" if s[0] == "top" else "f-j", net, items))

# Teensy signals that need no parts on this board
direct = ["| Teensy pin | Row | Signal | Goes to |\n|---|---|---|---|"]
DEST = {"FWD": "M3 J11", "REV": "M3 J11", "FS1": "M3 J11", "SEV_CAN_TX": "M3 J14", "SEV_CAN_RX": "M3 J14",
        "STEP": "M4 J12", "DIR": "M4 J12", "ENA": "M4 J12", "ALARM": "M4 J12", "INPOS": "M4 J12", "STEER_POT": "M4 J12",
        "BRAKE_PWM": "M5 J13", "BRAKE_DIR": "M5 J13", "BRAKE_FAULT": "M5 J13", "BRAKE_CS": "M5 J13", "BRAKE_POT": "M5 J13"}
for name in DEST:
    (ref, pin), = [n for n in sch[name] if n[0] == "U1"]
    h = TEENSY[pin]; r = int(h[1:])
    direct.append("| %s | %d (%s side) | %s | %s |" % ((TOPNAME if h[0] == "d" else BOTNAME)[r - 1], r, "top" if h[0] == "d" else "bottom", name, DEST[name]))

HEAD = open(os.path.dirname(os.path.abspath(__file__)) + "/breadboard_head.md").read()
open(P + "/docs/breadboard.md", "w").write(
    HEAD + "\n## Parts\n\n" + "\n".join(m) + "\n\n## Jumper wires\n\n" + "\n".join(w)
    + "\n\n## Wires leaving the board\n\n" + "\n".join(tm)
    + "\n\n## Teensy signals with no parts on this board\n\nThese go straight from a Teensy pin to another module. Use the free holes beside the pin (a-c on the top side, i-j on the bottom side).\n\n" + "\n".join(direct)
    + "\n\n## Every connection, strip by strip\n\nThe five holes of a strip (a-e or f-j in one row) are joined inside the board, so everything listed in one strip is connected together. A rail is one long strip. Spare Teensy pins with nothing attached are left out.\n\n" + "\n".join(rows) + "\n")
print("wrote breadboard.svg and breadboard.md")
