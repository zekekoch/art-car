#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of M5 Brake drive.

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

W, H = 1860, 1580
start(W, H, "M5 Brake drive: circuit",
      "Signals run left to right: the Teensy (M1) and the safety module (M2) are at the left, the PA-14P brake actuator at the right. "
      "Orange numbers match the list at the bottom.")

LX, RX = 270, 1560
AX1, AX2, AY1, AY2 = 700, 940, 170, 650     # U1 mux
BX1, BX2, BY1, BY2 = 1200, 1440, 170, 650   # U2 H-bridge

# ---- motor supply
term(LX, 110, "L", "J30.1", "VM", "M1 J15", note="motor supply, 16 AWG")
wire((LX, 110), (1280, 110), (1280, BY1))
netlabel(420, 102, "VM")
dot(1120, 110)
cap(1120, 110, 160, "C2 470u 50V"); gnd(1120, 160)
wire((LX, 170), (310, 170), (310, 180)); gnd(310, 180)
term(LX, 170, "L", "J30.2", "GND", "M1 J15")

# ---- U1
box(AX1, AY1, AX2, AY2)
text(760, 140, "U1 74HCT157", 15, INK, "start", "bold")
text(760, 157, "2-way selector (mux)", 12, GREY)
marker(680, 150, 3)
pwr(730, AY1, "+5V")
text(730, AY1 + 16, "16", 12, INK, "middle"); text(730, AY1 + 30, "VCC", 11, GREY, "middle")
def a_l(y, n, name):
    text(AX1 + 8, y + 4, f"{n}  {name}", 12)
def a_r(y, n, name):
    text(AX2 - 8, y + 4, f"{name}  {n}", 12, INK, "end")
text(AX1 + 12, 556, "S low: Z = I0 (Teensy)", 11, GREY)
text(AX1 + 12, 572, "S high: Z = I1 (override)", 11, GREY)

# Teensy inputs
term(LX, 240, "L", "J30.5", "BRAKE_PWM", "M1 J13")
wire((LX, 240), (AX1, 240)); a_l(240, 2, "I0a")
netlabel(580, 232, "BRAKE_PWM")
dot(340, 240); res(340, 240, 340, 310, "R1 10k"); gnd(340, 310)
term(LX, 350, "L", "J30.6", "BRAKE_DIR", "M1 J13")
wire((LX, 350), (AX1, 350)); a_l(350, 5, "I0b")
netlabel(580, 342, "BRAKE_DIR")
dot(410, 350); res(410, 350, 410, 420, "R2 10k"); gnd(410, 420)
marker(480, 212, 1)

# fixed inputs
a_l(280, 3, "I1a"); wire((AX1, 280), (660, 280)); pwr_left(660, 280, "+5V")
a_l(460, 11, "I0c"); wire((AX1, 460), (660, 460), (660, 468)); gnd(660, 468)
a_l(500, 10, "I1c"); wire((AX1, 500), (660, 500)); pwr_left(660, 500, "+5V")

# outputs
a_r(260, 4, "Za"); wire((AX2, 260), (BX1, 260)); netlabel(1070, 252, "PWM_DRV")
a_r(370, 7, "Zb"); wire((AX2, 370), (BX1, 370)); netlabel(1070, 362, "DIR_DRV")
a_r(480, 9, "Zc"); wire((AX2, 480), (960, 480))
res(960, 480, 1050, 480, "R6 1k")
led(1050, 480, 550, "#facc15", "D3 yellow"); gnd(1050, 550)
text(1066, 534, "override active", 11, GREY)
a_r(560, 12, "Zd"); wire((AX2, 560), (965, 560)); nc(965, 560)

# bottom pins
BUS = 685
wire((730, AY2), (730, 760))
text(730, AY2 - 22, "1", 12, INK, "middle"); text(730, AY2 - 8, "S", 11, GREY, "middle")
for x, n, name in ((790, 15, "E"), (835, 14, "I0d"), (880, 13, "I1d"), (920, 8, "GND")):
    wire((x, AY2), (x, BUS))
    text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, name, 11, GREY, "middle")
line(790, BUS, 920, BUS)
for x in (835, 855, 880):
    dot(x, BUS)
line(855, BUS, 855, BUS + 10); gnd(855, BUS + 10)

# ---- override inputs from M2
YN, YA = 760, 880
term(LX, YN, "L", "J31.2", "NEUTRAL", "M2", note="5 V while the neutral switch is closed")
wire((LX, YN), (540, YN))
dot(340, YN); res(340, YN, 340, YN + 70, "R4 10k"); gnd(340, YN + 70)
dot(480, YN); wire((480, YN), (480, 390), (AX1, 390)); a_l(390, 6, "I1b")
netlabel(590, 382, "NEUTRAL")
diode_h(540, 610, YN, "D2 1N4148")
wire((610, YN), (730, YN))
dot(650, YN); dot(690, YN)
res(690, YN, 690, YN + 70, "R5 10k"); gnd(690, YN + 70)
text(745, YN - 20, "OVERRIDE", 13, NET, "start", "bold")
text(745, YN - 5, "high when APPLY or NEUTRAL is high", 11, GREY)
term(LX, YA, "L", "J31.1", "APPLY", "M2", note="5 V = apply the brake now")
wire((LX, YA), (540, YA))
dot(340, YA); res(340, YA, 340, YA + 70, "R3 10k"); gnd(340, YA + 70)
diode_h(540, 610, YA, "D1 1N4148")
wire((610, YA), (650, YA), (650, YN))
marker(440, 822, 2)
wire((LX, 670), (310, 670), (310, 680)); gnd(310, 680)
term(LX, 670, "L", "J31.3", "GND", "M2")

# ---- +5V in
wire((LX, 560), (400, 560)); pwr(400, 560, "+5V")
dot(340, 560); cap(340, 560, 610, "C1 100n"); gnd(340, 610)
term(LX, 560, "L", "J30.3", "+5V", "M1 J13", note="feeds U1 and every +5V flag")

# ---- U2
box(BX1, BY1, BX2, BY2)
text(1300, 140, "U2 Pololu G2 24v13", 15, INK, "start", "bold")
text(1300, 157, "H-bridge motor driver", 12, GREY)
marker(1490, 150, 4)
text(1280, BY1 + 18, "VIN", 12, INK, "middle")
def b_l(y, name):
    text(BX1 + 8, y + 4, name, 12)
def b_r(y, name):
    text(BX2 - 8, y + 4, name, 12, INK, "end")
b_l(260, "PWM"); b_l(370, "DIR")
b_l(440, "SLP"); wire((BX1, 440), (1175, 440)); nc(1175, 440)
text(BX1 + 42, 444, "open: always awake", 11, GREY)
b_l(500, "3V3"); wire((BX1, 500), (1175, 500)); nc(1175, 500)
text(BX1 + 42, 504, "output, not used", 11, GREY)
b_l(580, "VREF")
res(1110, 580, BX1, 580, "R7 22k")
wire((1110, 580), (1110, 592)); gnd(1110, 592)
text(1190, 624, "current limit, about 5 A (placeholder)", 11, GREY, "end")
b_r(260, "OUTA"); wire((BX2, 260), (RX, 260))
term(RX, 260, "R", "J2.1", "BRAKE_M+", "actuator motor", note="positive here must retract (brake off)")
b_r(340, "OUTB"); wire((BX2, 340), (RX, 340))
term(RX, 340, "R", "J2.2", "BRAKE_M-", "actuator motor", note="16 AWG for both motor wires")
b_r(500, "VM"); wire((BX2, 500), (1465, 500)); nc(1465, 500)
text(1477, 504, "output, not used", 11, GREY)
for x, name in ((1260, "FLT"), (1330, "CS"), (1400, "GND")):
    text(x, BY2 - 9, name, 12, INK, "middle")
wire((1400, BY2), (1400, 680)); gnd(1400, 680)

# ---- fault
YF = 1010
wire((1260, BY2), (1260, YF), (LX, YF))
term(LX, YF, "L", "J30.7", "BRAKE_FAULT", "M1 J13", LARR)
netlabel(560, YF - 8, "BRAKE_FAULT")
dot(1100, YF)
res(1100, YF - 70, 1100, YF, "R8 10k")
line(1090, YF - 70, 1110, YF - 70); text(1100, YF - 76, "+3V3_SENS", 12, INK, "middle")
dot(880, YF)
led(880, YF - 55, YF, "#ef4444", "D4 red, lit on fault")
res(880, YF - 120, 880, YF - 55, "R9 1k")
line(870, YF - 120, 890, YF - 120); text(880, YF - 126, "+3V3_SENS", 12, INK, "middle")
marker(1200, 960, 5)

# ---- current sense
YC = 1090
wire((1330, BY2), (1330, YC), (1210, YC))
netlabel(1272, YC - 8, "CS_RAW")
res(1100, YC, 1210, YC, "R10 10k")
wire((1100, YC), (LX, YC))
term(LX, YC, "L", "J30.8", "BRAKE_CS", "M1 J13", LARR)
netlabel(560, YC - 8, "BRAKE_CS")
dot(700, YC); cap(700, YC, YC + 50, "C3 100n"); gnd(700, YC + 50)
text(1155, YC + 22, "40 mV/A + 50 mV. No capacitor directly on CS.", 11, GREY, "middle")

# ---- position pot
YS = 1190
term(LX, YS, "L", "J30.4", "+3V3_SENS", "M1 J13")
wire((LX, YS), (RX, YS))
netlabel(450, YS - 8, "+3V3_SENS")
text(900, YS - 8, "also feeds the +3V3_SENS flags", 11, GREY)
term(RX, YS, "R", "J2.3", "+3V3_SENS", "pot, top end")
marker(1490, YS - 30, 6)
YP = 1250
term(RX, YP, "R", "J2.4", "POT_WIPER", "pot wiper", LARR)
wire((RX, YP), (1210, YP))
res(1100, YP, 1210, YP, "R11 1k")
wire((1100, YP), (LX, YP))
term(LX, YP, "L", "J30.9", "BRAKE_POT", "M1 J13", LARR)
netlabel(450, YP - 8, "BRAKE_POT")
netlabel(1300, YP + 21, "POT_WIPER")
dot(1400, YP); res(1400, YP, 1400, YP + 70, "R12 1M"); gnd(1400, YP + 70)
dot(700, YP); cap(700, YP, YP + 50, "C4 100n"); gnd(700, YP + 50)
wire((RX, 1320), (1510, 1320), (1510, 1330)); gnd(1510, 1330)
term(RX, 1320, "R", "J2.5", "GND", "pot, bottom end")

# ---- what each stage does
bx, by = 40, 1400
for i, t in enumerate((
    "What each stage does",
    "1. BRAKE_PWM and BRAKE_DIR arrive from the Teensy at 3.3 V. R1 and R2 pull them low,",
    "    so a Teensy in reset commands no drive.",
    "2. APPLY and NEUTRAL arrive from M2 at 5 V. R3 and R4 hold them low when J31 is unwired.",
    "    D1 and D2 combine them into OVERRIDE (R5 holds it low).",
    "3. U1 passes the Teensy's PWM and DIR while OVERRIDE is low. When it goes high, PWM is tied",
    "    to 5 V, DIR copies NEUTRAL, and D3 lights.",
    "4. U2 switches VM onto the actuator. DIR high makes J2.1 positive. PWM low brakes the motor.",
    "    R7 sets the current limit.",
    "5. FLT pulls BRAKE_FAULT low on a fault and lights D4. CS reaches the Teensy through R10 + C3.",
    "6. Position pot: sensor 3.3 V out, wiper back through R11 + C4. R12 pulls a broken wiper wire to 0 V.",
)):
    text(bx, by + i * 15 + (i + 1) // 2 * 4 if i else by, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")

# ---- truth table
tx, ty = 880, 1400
text(tx, ty, "Who drives the H-bridge", 14, INK, "start", "bold")
cols = (0, 75, 165, 275, 385)
rows = (("APPLY", "NEUTRAL", "driver PWM", "driver DIR", "result"),
        ("low", "low", "Teensy", "Teensy", "normal closed-loop braking"),
        ("high", "low", "held on", "low", "extend at the current limit (brake on)"),
        ("any", "high", "held on", "high", "retract to the actuator's limit switch (brake off)"))
for r, row in enumerate(rows):
    for cx, cell in zip(cols, row):
        text(tx + cx, ty + 28 + r * 24, cell, 13, NET if r == 0 else INK, "start", "bold" if r == 0 else "normal")
line(tx, ty + 36, tx + 700, ty + 36, 1, GREY)
text(tx, ty + 28 + 4 * 24 + 6, "With J31 unwired, APPLY and NEUTRAL both read low and the Teensy always has control.", 12, GREY)
text(tx, ty + 28 + 5 * 24 + 2, "Not drawn: H1-H4, M3 mounting holes, no electrical connection.", 12, GREY)

finish()
