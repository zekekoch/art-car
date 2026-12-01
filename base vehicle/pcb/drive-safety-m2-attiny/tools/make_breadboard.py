"""Breadboard layout for M2 Safety on a standard 830-point board.

Checks the placement against docs/netlist.net, then writes docs/breadboard.svg
and docs/breadboard.md.

Board model: rows 1-63 along the length. Each row has two 5-hole strips,
a-e (top half) and f-j (bottom half). Rails: T+ T- above row a, B+ B- below row j.
"""
import sys, os, re
P = sys.argv[1]

# ---------------------------------------------------------------- placement
# two-lead parts: ref, value, hole of pin 1, hole of pin 2 (pin numbers as in the schematic)
PARTS = [
    ("C3", "100n", "T+28", "T-28"),
    ("R4", "10k", "a22", "T-22"),
    ("R14", "10k", "T+23", "a23"),
    ("R18", "1k", "d25", "d13"),
    ("D5", "red", "T-13", "a13"),
    ("R17", "1k", "c24", "c18"),
    ("D2", "green", "T-18", "a18"),
    ("R15", "1k", "b21", "b11"),
    ("D4", "yellow", "T-11", "a11"),
    ("R5", "10k", "h38", "h25"),
    ("R6", "10k", "i36", "i24"),
    ("R7", "4.7k", "b29", "b33"),
    ("R8", "100k", "a33", "T-33"),
    ("R9", "1k", "e39", "e34"),
    ("R10", "10k", "a38", "a39"),
    ("R11", "4.7k", "a40", "T-40"),
    ("R12", "1k", "d40", "d45"),
    ("D3", "green", "T-45", "a45"),
    ("R13", "1k", "e40", "e47"),
    ("R2", "10k", "j38", "B-38"),
    ("R3", "1k", "g38", "g44"),
    ("D1", "green", "B-44", "j44"),
    ("R1", "10k", "j36", "B-36"),
    ("F1", "100mA", "B+34", "j34"),
    ("R16", "2.2k", "j32", "B-32"),
]
# U1 DIP-14, notch toward row 63: pins 1-7 in e26 down to e20, pins 8-14 in f20 up to f26
IC = {str(i + 1): "e%d" % (26 - i) for i in range(7)}
IC.update({str(8 + i): "f%d" % (20 + i) for i in range(7)})
# TO-92, flat face toward the bottom half: E B C left to right
TRANS = [("Q1", "2N3904", {"1": "c32", "2": "c33", "3": "c34"}),
         ("Q2", "2N3906", {"1": "c38", "2": "c39", "3": "c40"})]
# jumper wires: from, to, colour, what[, two curve control points]
WIRES = [
    ("a26", "T+26", "red", "U1 pin 1 to +5V"),
    ("j26", "B-26", "black", "U1 pin 14 to GND"),
    ("a32", "T-32", "black", "Q1 emitter to GND"),
    ("g22", "c29", "orange", "EN: U1 pin 10 to the 4.7k", "j28", "f28"),
    ("g23", "b40", "green", "+5V_SAFE to U1 pin 11", "j30", "e30"),
    ("e38", "f38", "blue", "LOOP_C across the centre"),
    ("T+61", "B+61", "red", "Join the +5V rails"),
    ("T-62", "B-62", "black", "Join the GND rails"),
]
# stand-ins for the two switches
LINKS = [
    ("g34", "g36", "Neutral switch link (J7 pins 1-2). Move the g36 end to g32 for neutral"),
    ("f36", "i38", "E-stop link (J9 pins 1-2). Pull to simulate the e-stop"),
]
NEUTRAL_HOLE = "g32"
# off-board wires: hole, net, what it goes to
TERMS = [
    ("T+2", "+5V", "M1 J10 pin 4, and ISP pin 2"),
    ("T-3", "GND", "M1 J10 pin 3, and ISP pin 6"),
    ("b22", "HEARTBEAT", "M1 J10 pin 2 (Teensy pin 28)"),
    ("a47", "SAFE_OK", "M1 J10 pin 1"),
    ("f32", "NEUTRAL", "M1 J10 pin 5, and M5 J31 pin 2"),
    ("j23", "+5V_SAFE", "M3 (PhotoMOS LED supply)"),
    ("a21", "APPLY", "M5 J31 pin 1"),
    ("j20", "ISP_MISO", "ISP pin 1"),
    ("j21", "ISP_SCK", "ISP pin 3"),
    ("a20", "ISP_MOSI", "ISP pin 4"),
    ("b23", "RESET_N", "ISP pin 5"),
]

# label placement exceptions (by reference)
LEFT, UNDER, BELOW = (), ("R10", "R7"), ("R9", "R13", "R6", "R18")
# ---------------------------------------------------------------- connectivity
def strip(h):
    """Electrical node a hole belongs to."""
    if h[0] in "TB":
        return h[:2]                      # whole rail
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
for n, h in IC.items():
    take(h, "U1"); pinhole[("U1", n)] = h
for ref, val, pins in TRANS:
    for n, h in pins.items():
        take(h, ref); pinhole[(ref, n)] = h
for a, b, col, what, *via in WIRES:
    take(a, "wire"); take(b, "wire"); union(strip(a), strip(b))
for h, net, what in TERMS:
    take(h, "term " + net)
for a, b, what in LINKS:
    take(a, "link"); take(b, "link")

# schematic netlist: {net: set((ref, pin))}, connectors left out
t = open(P + "/docs/netlist.net").read()
t = t[t.find("(nets"):]
sch = {}
for blk in t.split("(net\n")[1:]:
    name = re.search(r'\(name "([^"]+)"', blk).group(1).lstrip("/")
    nodes = set(re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk))
    nodes = {n for n in nodes if not n[0].startswith("J")}
    if nodes and not name.startswith("unconnected"):
        sch[name] = nodes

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
for (a, b, what), nets in zip(LINKS, [("LOOP_A", "LOOP_B"), ("LOOP_B", "LOOP_C")]):
    got = (node_net.get(find(strip(a))), node_net.get(find(strip(b))))
    if got != nets:
        errors.append("link %s-%s joins %s" % (a, b, got))
if node_net.get(find(strip(NEUTRAL_HOLE))) != "NEUTRAL":
    errors.append("neutral test hole is not NEUTRAL")
if errors:
    print("\n".join(errors)); sys.exit(1)
print("placement matches the schematic: %d nets, %d pins" % (len(sch), len(pinhole)))

# ---------------------------------------------------------------- drawing
S = 13.0                       # hole pitch in px
X0, YT = 60, 120
ROWY = {"T+": YT, "T-": YT + S}
for i, c in enumerate("abcde"):
    ROWY[c] = YT + 3.2 * S + i * S
for i, c in enumerate("fghij"):
    ROWY[c] = ROWY["e"] + 3 * S + i * S
ROWY["B+"] = ROWY["j"] + 2.2 * S
ROWY["B-"] = ROWY["B+"] + S
W = X0 * 2 + 62 * S
H = ROWY["B-"] + 282

def xy(h):
    if h[0] in "TB":
        return X0 + (int(h[2:]) - 1) * S, ROWY[h[:2]]
    return X0 + (int(h[1:]) - 1) * S, ROWY[h[0]]

o = []
A = o.append
A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="-apple-system, Helvetica, Arial, sans-serif">' % (W, H))
A('<title>M2 Safety breadboard layout</title>')
A('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
A('<text x="20" y="26" font-size="16" font-weight="600" fill="#222">M2 Safety, ATtiny84 option, on an 830-point breadboard</text>')
A('<text x="20" y="44" font-size="11.5" fill="#555">Rows 1-63 left to right. Strips a-e and f-j each join five holes in a row. Numbered orange dots are wires that leave the board.</text>')
A('<rect x="%g" y="%g" width="%g" height="%g" rx="8" fill="#f4f1e8" stroke="#b9b4a3"/>' % (X0 - 22, YT - 16, 62 * S + 44, ROWY["B-"] - YT + 32))
A('<rect x="%g" y="%g" width="%g" height="%g" fill="#e6e1d2"/>' % (X0 - 22, ROWY["e"] + S * 0.9, 62 * S + 44, S * 1.2))
for rail, col in (("T+", "#c0392b"), ("T-", "#2c5aa0"), ("B+", "#c0392b"), ("B-", "#2c5aa0")):
    y = ROWY[rail] + (-7 if rail[1] == "+" else 7)
    A('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="1"/>' % (X0 - 6, y, X0 + 62 * S + 6, y, col))
    A('<text x="%g" y="%g" font-size="10" fill="%s" text-anchor="end">%s</text>' % (X0 - 26, ROWY[rail] + 3.5, col, "+5V" if rail[1] == "+" else "GND"))
    for r in range(1, 64):
        if (r - 1) % 6 != 5:
            A('<circle cx="%g" cy="%g" r="1.6" fill="#8d8878"/>' % (X0 + (r - 1) * S, ROWY[rail]))
for c in "abcdefghij":
    A('<text x="%g" y="%g" font-size="9" fill="#777" text-anchor="end">%s</text>' % (X0 - 10, ROWY[c] + 3, c))
    for r in range(1, 64):
        A('<circle cx="%g" cy="%g" r="1.6" fill="#8d8878"/>' % (X0 + (r - 1) * S, ROWY[c]))
for r in range(1, 64):
    five = r == 1 or r % 5 == 0
    for y in (YT - 21, ROWY["e"] + 1.5 * S + 3, ROWY["B-"] + 28):
        A('<text x="%g" y="%g" font-size="%g" fill="%s" text-anchor="middle"%s>%d</text>'
          % (X0 + (r - 1) * S, y, 8.5 if five else 7.5, "#333" if five else "#888", ' font-weight="600"' if five else "", r))

def lab(x, y, s, size=9, anchor="middle", fill="#111", bold=False):
    # Illustrator ignores paint-order, so the halo is a separate copy of the text drawn underneath
    w = ' font-weight="600"' if bold else ""
    A('<text x="%g" y="%g" font-size="%g" text-anchor="%s" fill="#f4f1e8" stroke="#f4f1e8" stroke-width="2.5" stroke-linejoin="round"%s>%s</text>'
      % (x, y, size, anchor, w, s))
    A('<text x="%g" y="%g" font-size="%g" text-anchor="%s" fill="%s"%s>%s</text>' % (x, y, size, anchor, fill, w, s))

COL = {"red": "#c0392b", "black": "#222222", "orange": "#e67e22", "blue": "#2471a3", "green": "#1e8449"}
for a, b, col, what, *via in WIRES:
    (x1, y1), (x2, y2) = xy(a), xy(b)
    if via:
        (cx1, cy1), (cx2, cy2) = xy(via[0]), xy(via[1])
        A('<path d="M%g %g C%g %g %g %g %g %g" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>' % (x1, y1, cx1, cy1, cx2, cy2, x2, y2, COL[col]))
        continue
    if abs(x1 - x2) > 1 and abs(y1 - y2) > 1:      # diagonal jumper: draw as a curve
        A('<path d="M%g %g Q%g %g %g %g" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>'
          % (x1, y1, (x1 + x2) / 2, min(y1, y2) - 30, x2, y2, COL[col])
          if a not in ("h36", "a16") else '<path d="M%g %g C%g %g %g %g %g %g" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>'
          % (x1, y1, x1 - 6 * S, y1, x2 + 5 * S, y2 + S, x2, y2, COL[col]))
    else:
        A('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>' % (x1, y1, x2, y2, COL[col]))
for a, b, what in LINKS:
    (x1, y1), (x2, y2) = xy(a), xy(b)
    A('<path d="M%g %g Q%g %g %g %g" fill="none" stroke="#8e44ad" stroke-width="2.6" stroke-dasharray="5 3" stroke-linecap="round"/>'
      % (x1, y1, (x1 + x2) / 2, max(y1, y2) + 12, x2, y2))

nx, ny = xy("g32")
A('<circle cx="%g" cy="%g" r="5.5" fill="none" stroke="#8e44ad" stroke-width="1.6" stroke-dasharray="3 2"/>' % (nx, ny))
# IC
x1, y1 = xy("e20"); x2, y2 = xy("f26"); NOTCH = x2 + 1
A('<rect x="%g" y="%g" width="%g" height="%g" rx="2" fill="#333" />' % (x1 - 6, y1 - 2, x2 - x1 + 12, y2 - y1 + 4))
A('<circle cx="%g" cy="%g" r="3" fill="#888"/>' % (NOTCH, (y1 + y2) / 2))
A('<text x="%g" y="%g" font-size="10" fill="#fff" text-anchor="middle">ATtiny84A</text>' % ((x1 + x2) / 2 + 3, (y1 + y2) / 2 + 3.5))
for n, h in IC.items():
    x, y = xy(h)
    A('<circle cx="%g" cy="%g" r="2.6" fill="#bbb"/>' % (x, y))
A('<text x="%g" y="%g" font-size="7.5" fill="#fff" text-anchor="middle">1</text>' % (x2, y1 + 10))
A('<text x="%g" y="%g" font-size="7.5" fill="#fff" text-anchor="middle">14</text>' % (x2, y2 - 5))

# stagger the labels of parts that drop into a rail, three levels, left to right
LEVEL = {}
for side in "TB":
    vs = sorted((xy(h1)[0], ref) for ref, val, h1, h2 in PARTS if side in (h1[0], h2[0]))
    for n, (_, ref) in enumerate(vs):
        LEVEL[ref] = n % 3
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
        A('<ellipse cx="%g" cy="%g" rx="6" ry="5" fill="#e0a030" stroke="#8a6d3b"/>' % (mx, my))
    elif ref[0] == "F":
        A('<ellipse cx="%g" cy="%g" rx="6" ry="7" fill="#f0d040" stroke="#8a6d3b"/>' % (mx, my))
    elif ref[0] == "D":
        A('<circle cx="%g" cy="%g" r="6.5" fill="%s" stroke="#555"/>' % (mx, my, LEDCOL[val]))
        A('<text x="%g" y="%g" font-size="8" fill="#111" text-anchor="middle">+</text>' % (xb + 7, yb + 3))
    span = abs(xa - xb) / S
    if not horiz:                                   # part into a rail: value, staggered outside the rail
        top = "T" in (h1[0], h2[0])
        k = LEVEL[ref]
        ly = (YT - 34 - 10 * k) if top else (ROWY["B-"] + 42 + 10 * k)
        lab(mx, ly, val, size=8.5)
    elif span < 3:                                  # short part: value beside it
        if ref in LEFT:
            lab(min(xa, xb) - 9, my + 3, val, anchor="end")
        elif ref in UNDER:
            lab(mx, my + 13, val)
        else:
            lab(max(xa, xb) + 9, my + 3, val, anchor="start")
    elif ref in BELOW:
        lab(mx, my + 14, val)
    else:
        lab(mx, my - 6, val)

for ref, val, pins in TRANS:
    x1, y = xy(pins["1"]); x3, _ = xy(pins["3"])
    A('<path d="M%g %g A%g %g 0 0 1 %g %g Z" fill="#333"/>' % (x1 - 5, y + 5, (x3 - x1) / 2 + 5, 13, x3 + 5, y + 5))
    for n, nm in (("1", "E"), ("2", "B"), ("3", "C")):
        x, _ = xy(pins[n])
        A('<text x="%g" y="%g" font-size="7.5" fill="#fff" text-anchor="middle">%s</text>' % (x, y + 3, nm))
    lab((x1 + x3) / 2, y + 17, val)

# off-board wires: numbered markers, listed under the board
for i, (h, net, what) in enumerate(TERMS):
    x, y = xy(h)
    A('<circle cx="%g" cy="%g" r="6" fill="#d35400" stroke="#fff" stroke-width="1"/>' % (x, y))
    A('<text x="%g" y="%g" font-size="8.5" fill="#fff" text-anchor="middle" font-weight="600">%d</text>' % (x, y + 3, i + 1))
    lx, ly = 20 + (i % 2) * 440, ROWY["B-"] + 84 + (i // 2) * 18
    A('<circle cx="%g" cy="%g" r="6" fill="#d35400"/>' % (lx + 6, ly - 4))
    A('<text x="%g" y="%g" font-size="8.5" fill="#fff" text-anchor="middle" font-weight="600">%d</text>' % (lx + 6, ly - 1, i + 1))
    A('<text x="%g" y="%g" font-size="11" fill="#333"><tspan font-weight="600">%s</tspan> (%s) to %s</text>'
      % (lx + 18, ly, net, h if h[0] not in "TB" else ("top %s rail" % ("+5V" if h[1] == "+" else "GND")), what))

ly = ROWY["B-"] + 210
A('<line x1="20" y1="%g" x2="44" y2="%g" stroke="#8e44ad" stroke-width="2.6" stroke-dasharray="5 3"/>' % (ly, ly))
A('<text x="50" y="%g" font-size="11" fill="#333">Purple dashed: links standing in for the neutral switch (g34-g36) and e-stop pole 2 (f36-i38)</text>' % (ly + 4))
A('<text x="50" y="%g" font-size="11" fill="#333">LEDs: + marks the long lead. Transistors: flat face toward row j. References (R1, C2 ...) and every hole are in breadboard.md.</text>' % (ly + 22))
A('<circle cx="32" cy="%g" r="5.5" fill="none" stroke="#8e44ad" stroke-width="1.6" stroke-dasharray="3 2"/>' % (ly + 54))
A('<text x="50" y="%g" font-size="11" fill="#333">Purple ring at g32: where the neutral link\'s end goes to test neutral (connects 5 V to the NEUTRAL row).</text>' % (ly + 58))
A('<text x="50" y="%g" font-size="11" fill="#333">If your board\'s rails are split at the middle, bridge each one at rows 31-32.</text>' % (ly + 40))
A('</svg>')
open(P + "/docs/breadboard.svg", "w").write("\n".join(o) + "\n")

# ---------------------------------------------------------------- table
def rail(h):
    if h[0] in "TB":
        return "%s %s rail" % ("top" if h[0] == "T" else "bottom", "+5V" if h[1] == "+" else "GND")
    return h
m = []
m.append("| Part | Value | Lead 1 | Lead 2 | Note |\n|---|---|---|---|---|")
m.append("| U1 | ATtiny84A (DIP-14) | pin 1 in e26 | pin 14 in f26 | Notch toward row 63 (reversed from the 74HCT123 layout); covers rows 20-26. Program it first |")
for ref, val, pins in TRANS:
    m.append("| %s | %s | E %s, B %s | C %s | Flat face toward row j |" % (ref, val, pins["1"], pins["2"], pins["3"]))
for ref, val, h1, h2 in sorted(PARTS, key=lambda p: (p[0][0], int(p[0][1:]))):
    note = ""
    if ref[0] == "D":
        note = "Lead 1 is the short lead (cathode)"
    if ref == "C3":
        note = "Straight across the two top rails"
    if ref in ("R5", "R6"):
        note = "Long span: use the full lead length"
    if ref == "R10":
        note = "Stands upright"
    m.append("| %s | %s | %s | %s | %s |" % (ref, val, rail(h1), rail(h2), note))
w = ["| From | To | Colour | Purpose |\n|---|---|---|---|"]
for a, b, col, what, *via in WIRES:
    w.append("| %s | %s | %s | %s |" % (rail(a), rail(b), col, what))
for a, b, what in LINKS:
    w.append("| %s | %s | any | %s |" % (a, b, what))
# ---- every used hole, grouped by the strip it sits in
PIN = {"1":"VCC","2":"fault LED out","3":"heartbeat LED out","4":"RESET","5":"HEARTBEAT in","6":"APPLY out","7":"MOSI","8":"MISO","9":"SCK","10":"enable out","11":"+5V_SAFE in","12":"LOOP_B in","13":"LOOP_C in","14":"GND"}
QPIN = {"1": "emitter", "2": "base", "3": "collector"}
entries = {}
def note(h, what):
    entries.setdefault(strip(h), []).append((h, what))
def far(h):
    return rail(h)
for ref, val, h1, h2 in PARTS:
    kind = {"R": "resistor", "C": "capacitor", "D": "LED", "F": "fuse"}[ref[0]]
    e1, e2 = ("short lead", "long lead") if ref[0] == "D" else ("", "")
    note(h1, "%s %s (%s)%s, other end in %s" % (val, kind, ref, " " + e1 if e1 else "", far(h2)))
    note(h2, "%s %s (%s)%s, other end in %s" % (val, kind, ref, " " + e2 if e2 else "", far(h1)))
for n, h in IC.items():
    note(h, "chip pin %s: %s" % (n, PIN[n]))
for ref, val, pins in TRANS:
    for n, h in pins.items():
        note(h, "%s %s" % (val, QPIN[n]))
for a, b, col, what, *via in WIRES:
    note(a, "%s jumper to %s" % (col, far(b))); note(b, "%s jumper to %s" % (col, far(a)))
for a, b, what in LINKS:
    lname = what.split(" (")[0].lower()
    note(a, "%s, other end in %s" % (lname, b)); note(b, "%s, other end in %s" % (lname, a))
for i, (h, net, what) in enumerate(TERMS):
    note(h, "wire off the board, marker %d: %s" % (i + 1, what))
note(NEUTRAL_HOLE, "empty. Parking spot: the neutral link's end goes here for the neutral test")
def skey(s):
    return (0, 0, 0) if isinstance(s, str) and s[0] == "T" else (2, 0, 0) if isinstance(s, str) else (1, s[1], 0 if s[0] == "top" else 1)
rows = ["| Strip | Signal on it | What is plugged in |\n|---|---|---|"]
for s in sorted(entries, key=lambda s: (s[1], 0 if s[0] == "top" else 1) if not isinstance(s, str) else (100 + "T+T-B+B-".index(s), 0)):
    if isinstance(s, str):
        continue                                   # rails are covered by the other tables
    net = node_net.get(find(s), "not connected")
    label = "row %d, %s" % (s[1], "a-e" if s[0] == "top" else "f-j")
    items = "<br>".join("**%s** %s" % (h, w) for h, w in sorted(entries[s]))
    rows.append("| %s | %s | %s |" % (label, net, items))
BYROW = "\n".join(rows)
tm = ["| Hole | Signal | Goes to |\n|---|---|---|"]
for h, net, what in TERMS:
    tm.append("| %s | %s | %s |" % (rail(h) if h[0] in "TB" else h, net, what))
HEAD = open(os.path.dirname(os.path.abspath(__file__)) + "/breadboard_head.md").read()
open(P + "/docs/breadboard.md", "w").write(
    HEAD + "\n## Parts\n\n" + "\n".join(m) + "\n\n## Jumper wires\n\n" + "\n".join(w) + "\n\n## Wires leaving the board\n\n" + "\n".join(tm) + "\n\n## Every connection, strip by strip\n\nThe five holes of a strip (a-e or f-j in one row) are joined inside the board, so everything listed in one strip is connected together. A rail is one long strip.\n\n" + BYROW + "\n")
print("wrote breadboard.svg and breadboard.md")
