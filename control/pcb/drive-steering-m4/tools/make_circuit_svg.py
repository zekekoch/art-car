#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of M4 Steering interface.

Hand-placed drawing for understanding the circuit. The KiCad schematic and
docs/netlist.net remain the reference; this file is not checked against them.
"""
import os

o = []
late = []
INK = "#1d1d1f"
GREY = "#6b7280"
NET = "#0b5cad"
RARR = "&#8594;"
LARR = "&#8592;"

def line(x1, y1, x2, y2, w=2, c=INK):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')

def wire(*pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        line(a, b, c, d)

def dot(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{INK}"/>')

def text(x, y, s, size=13, c=INK, anchor="start", weight="normal"):
    if s.startswith("    "):          # continuation line: indent under the text above
        x, s = x + 18, s.lstrip()
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

def gnd(x, y):
    line(x - 12, y, x + 12, y)
    line(x - 7, y + 5, x + 7, y + 5)
    line(x - 3, y + 10, x + 3, y + 10)

def pwr(x, y, label):
    """Supply flag: short stem up from (x, y), a bar, the rail name above it."""
    line(x, y, x, y - 14)
    line(x - 10, y - 14, x + 10, y - 14)
    text(x, y - 20, label, 12, INK, "middle")

def pwr_left(x, y, label):
    """Supply tie drawn sideways: a bar at (x, y) with the rail name to its left."""
    line(x, y - 8, x, y + 8)
    text(x - 7, y + 4, label, 12, INK, "end")

def res(x1, y1, x2, y2, val):
    """Axis-aligned resistor between two points, reference and value beside it."""
    if x1 == x2:
        m = (y1 + y2) / 2
        line(x1, y1, x1, m - 20); line(x1, m + 20, x1, y2)
        o.append(f'<rect x="{x1-7}" y="{m-20}" width="14" height="40" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        text(x1 + 13, m + 5, val, 13)
    else:
        m = (x1 + x2) / 2
        line(x1, y1, m - 20, y1); line(m + 20, y1, x2, y1)
        o.append(f'<rect x="{m-20}" y="{y1-7}" width="40" height="14" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        text(m, y1 - 13, val, 13, INK, "middle")

def cap(x, y1, y2, val):
    """Vertical capacitor from y1 down to y2."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 4); line(x, m + 4, x, y2)
    line(x - 12, m - 4, x + 12, m - 4, 3); line(x - 12, m + 4, x + 12, m + 4, 3)
    text(x + 18, m + 5, val, 13)

def led(x, y1, y2, colour, name):
    """Vertical LED, current flows downward."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="{colour}" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    text(x + 16, m + 5, name, 13)

def diode_h(x1, x2, y, name):
    """Horizontal diode, current flows left to right."""
    m = (x1 + x2) / 2
    line(x1, y, m - 10, y); line(m + 10, y, x2, y)
    o.append(f'<polygon points="{m-10},{y-10} {m-10},{y+10} {m+10},{y}" fill="{INK}" stroke="{INK}" stroke-width="2"/>')
    line(m + 10, y - 10, m + 10, y + 10)
    text(m, y - 17, name, 13, INK, "middle")

def nc(x, y):
    """Not-connected cross."""
    line(x - 5, y - 5, x + 5, y + 5); line(x - 5, y + 5, x + 5, y - 5)

def marker(x, y, n):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#f59e0b" stroke="{INK}" stroke-width="1.5"/>')
    text(x, y + 4.5, str(n), 12, INK, "middle", "bold")

def netlabel(x, y, name):
    text(x, y, name, 13, NET, "middle", "bold")

def term(x, y, side, pin, net, far, arrow=RARR, note=None):
    """Off-board terminal: a square at (x, y), labelled with connector pin, net and far end.

    side "L": label sits to the left and reads "far -> pin NET".
    side "R": label sits to the right and reads "pin NET -> far".
    """
    late.append(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    p = f'<tspan font-weight="bold">{pin}</tspan>'
    n = f'<tspan font-weight="bold" fill="{NET}">{net}</tspan>'
    if side == "L":
        late.append(f'<text x="{x-13}" y="{y+4}" font-size="13" fill="{INK}" text-anchor="end">{far} {arrow} {p} {n}</text>')
        if note:
            late.append(f'<text x="{x-13}" y="{y+19}" font-size="11" fill="{GREY}" text-anchor="end">{note}</text>')
    else:
        late.append(f'<text x="{x+13}" y="{y+4}" font-size="13" fill="{INK}" text-anchor="start">{p} {n} {arrow} {far}</text>')
        if note:
            late.append(f'<text x="{x+13}" y="{y+19}" font-size="11" fill="{GREY}" text-anchor="start">{note}</text>')

def box(x1, y1, x2, y2):
    o.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="#fef9c3" stroke="{INK}" stroke-width="2.5"/>')

def start(w, h, title, sub):
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Helvetica, Arial, sans-serif">')
    o.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
    text(40, 36, title, 20, INK, "start", "bold")
    text(40, 58, sub, 12, GREY)

def finish():
    o.extend(late)
    o.append("</svg>")
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "circuit.svg")
    open(out, "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("wrote", os.path.normpath(out))

W, H = 1560, 1330
start(W, H, "M4 Steering interface: circuit",
      "Signals run left to right: the Teensy on M1 is at the left, the CL86T stepper driver and the angle pot at the right. "
      "Orange numbers match the list at the bottom.")

LX, RX = 250, 1180          # terminal columns: J20 on the left, J3 / J4 on the right
CX1, CX2, CY1, CY2 = 660, 900, 170, 470   # U1

# ---- +5V rail, fuse, +5V_DRV
RAIL = 120
term(LX, RAIL, "L", "J20.6", "+5V", "Core J12.6")
wire((LX, RAIL), (1000, RAIL))
netlabel(350, RAIL - 8, "+5V")
o.append(f'<rect x="1000" y="{RAIL-9}" width="60" height="18" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(1000, RAIL, 1060, RAIL, 1.5)
text(1030, RAIL - 16, "F1 500mA polyfuse", 13, INK, "middle")
wire((1060, RAIL), (RX, RAIL))
term(RX, RAIL, "R", "J3.1", "+5V_DRV", "CL86T PUL+, DIR+, ENA+", note="join the three plus inputs at the driver")
marker(940, 96, 3)
dot(580, RAIL)
cap(580, RAIL, 170, "C1 0.1µF"); gnd(580, 170)

# ---- U1
box(CX1, CY1, CX2, CY2)
text(780, 250, "U1 74AHCT125", 15, INK, "middle", "bold")
text(780, 267, "5 V buffer, 4 gates", 12, GREY, "middle")
marker(780, 340, 2)
for x, n, name in ((740, 14, "VCC"), (790, 13, "4OE")):
    wire((x, CY1), (x, RAIL)); dot(x, RAIL)
    text(x, CY1 + 16, str(n), 12, INK, "middle"); text(x, CY1 + 30, name, 11, GREY, "middle")
wire((840, CY1), (840, 148)); nc(840, 148)
text(840, CY1 + 16, "11", 12, INK, "middle"); text(840, CY1 + 30, "4Y", 11, GREY, "middle")
text(855, 152, "spare gate 4: pin 13 high turns it off, pin 11 open", 11, GREY)
BUS = 500
for x, n, name in ((690, 1, "1OE"), (735, 4, "2OE"), (780, 10, "3OE"), (825, 12, "4A"), (870, 7, "GND")):
    wire((x, CY2), (x, BUS))
    text(x, CY2 - 22, str(n), 12, INK, "middle"); text(x, CY2 - 8, name, 11, GREY, "middle")
line(690, BUS, 870, BUS)
for x in (735, 780, 825):
    dot(x, BUS)
line(780, BUS, 780, BUS + 12); gnd(780, BUS + 12)
text(780, BUS + 42, "enable pins low: gates 1-3 always on", 11, GREY, "middle")

# ---- three outputs
for y, net, pi, po, g, r, jp, far in ((210, "STEP", 2, 3, 1, "R1", 1, "PUL-"),
                                      (300, "DIR", 5, 6, 2, "R2", 2, "DIR-"),
                                      (390, "ENA", 9, 8, 3, "R3", 3, "ENA-")):
    term(LX, y, "L", f"J20.{jp}", net, f"Core J12.{jp}")
    wire((LX, y), (CX1, y))
    netlabel(360, y - 8, net)
    dot(480, y)
    res(480, y - 56, 480, y, f"{r} 10k")
    line(470, y - 56, 490, y - 56); text(480, y - 62, "+3V3", 12, INK, "middle")
    text(CX1 + 8, y + 4, f"{pi}  {g}A", 12)
    text(CX2 - 8, y + 4, f"{g}Y  {po}", 12, INK, "end")
    wire((CX2, y), (RX, y))
    netlabel(1040, y - 8, net + "_N")
    term(RX, y, "R", f"J3.{jp + 1}", net + "_N", "CL86T " + far)
marker(300, 172, 1)

wire((RX, 470), (1140, 470), (1140, 480)); gnd(1140, 480)
term(RX, 470, "R", "J3.7", "GND", "CL86T ALM- and PEND-")

# ---- supplies in from M1
wire((LX, 550), (300, 550)); pwr(300, 550, "+3V3")
term(LX, 550, "L", "J20.8", "+3V3", "Core J12.8")
text(322, 554, "feeds every +3V3 flag", 11, GREY)
wire((LX, 605), (300, 605), (300, 615)); gnd(300, 615)
term(LX, 605, "L", "J20.7", "GND", "Core J12.7")
text(322, 609, "every ground symbol", 11, GREY)

# ---- alarm and in-position, right to left
def sense(y, net, jp, j3, far, rpu, rled, d, colour, rser, c):
    term(RX, y, "R", f"J3.{j3}", net + "_IN", "CL86T " + far, LARR)
    wire((RX, y), (870, y))
    res(760, y, 870, y, f"{rser} 1k")
    wire((760, y), (LX, y))
    term(LX, y, "L", f"J20.{jp}", net, f"Core J12.{jp}", LARR)
    netlabel(450, y - 8, net)
    netlabel(1040, y + 21, net + "_IN")
    dot(1130, y)
    res(1130, y - 70, 1130, y, f"{rpu} 4.7k")
    line(1120, y - 70, 1140, y - 70); text(1130, y - 76, "+3V3", 12, INK, "middle")
    dot(950, y)
    led(950, y - 55, y, colour[0], f"{d} {colour[1]}, lit while low")
    res(950, y - 120, 950, y - 55, f"{rled} 1k")
    line(940, y - 120, 960, y - 120); text(950, y - 126, "+3V3", 12, INK, "middle")
    dot(660, y)
    cap(660, y, y + 50, f"{c} 0.1µF"); gnd(660, y + 50)

sense(690, "ALARM", 4, 5, "ALM+", "R4", "R6", "D1", ("#ef4444", "red"), "R5", "C2")
sense(870, "INPOS", 5, 6, "PEND+", "R7", "R9", "D2", ("#22c55e", "green"), "R8", "C3")
marker(850, 630, 4)

# ---- angle pot
Y = 990
term(LX, Y, "L", "J20.10", "+3V3_SENS", "Core J12.10")
wire((LX, Y), (RX, Y))
netlabel(450, Y - 8, "+3V3_SENS")
term(RX, Y, "R", "J4.1", "+3V3_SENS", "pot, top end")
marker(850, Y - 30, 5)
Y = 1050
term(RX, Y, "R", "J4.2", "POT_WIPER", "pot wiper", LARR)
wire((RX, Y), (870, Y))
res(760, Y, 870, Y, "R10 1k")
wire((760, Y), (LX, Y))
term(LX, Y, "L", "J20.9", "STEER_POT", "Core J12.9", LARR)
netlabel(450, Y - 8, "STEER_POT")
netlabel(955, Y + 21, "POT_WIPER")
dot(1040, Y)
res(1040, Y, 1040, Y + 70, "R11 1M"); gnd(1040, Y + 70)
dot(660, Y)
cap(660, Y, Y + 50, "C4 0.1µF"); gnd(660, Y + 50)
wire((RX, 1120), (1140, 1120), (1140, 1130)); gnd(1140, 1130)
term(RX, 1120, "R", "J4.3", "GND", "pot, bottom end")

# ---- what each stage does
bx, by = 40, 1185
for i, t in enumerate((
    "What each stage does",
    "1. STEP, DIR and ENA arrive from the Teensy at 3.3 V. R1-R3 pull them high, so a Teensy in reset sends no steps and leaves the driver enabled.",
    "2. U1 repeats each signal at 5 V. An output going low sinks current through the CL86T's optocoupler, so LOW from the Teensy means on.",
    "3. F1 feeds 5 V to the plus side of all three optocouplers and resets itself after a short in the cable.",
    "4. ALM and PEND are transistors in the driver that pull to ground. R4 / R7 pull the line up to 3.3 V, the LED lights while it is low,",
    "    and 1 k + 100 n filters it on the way to the Teensy.",
    "5. The pot runs from the sensor 3.3 V. Its wiper returns through R10 + C4. R11 pulls a broken wiper wire to 0 V, so a near-zero reading is a fault.",
)):
    text(bx, by + i * 19, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")
text(bx, by + 7 * 19 + 4, "Not drawn: H1-H4, M3 mounting holes, no electrical connection.", 12, GREY)

finish()
