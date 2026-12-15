#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of M5 Brake.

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

def tp(x, y, name, below=True):
    """A test pin: a single header pin on the top of the board."""
    o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#ffe08a" stroke="{INK}" stroke-width="2"/>')
    text(x, y + 21 if below else y - 11, name, 11, INK, "middle", "bold")

def gnds(x, y):
    """The sense ground flag: GND_S, joined to GND only through JP2."""
    line(x - 10, y, x + 10, y); text(x, y + 14, "GND_S", 12, INK, "middle")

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

W, H = 2000, 1520
start(W, H, "M5 Brake rev B: circuit",
      "Signals run left to right: M1 (Core) and M2 (Safety) are at the left, the actuator at the right. "
      "Orange numbers match the list at the bottom. Yellow circles are the test pins.")

LX, RX = 250, 1660                       # terminal columns
AX1, AX2, AY1, AY2 = 600, 1050, 330, 560   # U1
BX1, BX2, BY1, BY2 = 1240, 1500, 150, 620  # U2

# ---- motor supply
term(LX, 180, "L", "J32.1", "VM", "Core J15.1", note="16 AWG; the lower pole of the WAGO")
wire((LX, 180), (BX1, 180)); netlabel(400, 172, "VM")
term(LX, 240, "L", "J32.2", "PGND", "Core J15.2", note="16 AWG; the upper pole")
wire((LX, 240), (BX1, 240)); netlabel(400, 232, "PGND")
dot(560, 180); dot(560, 240)
cap(560, 180, 240, "C2 470µF 50V"); text(540, 200, "+", 14, INK, "middle")
marker(700, 210, 1)
tp(330, 180, "TP7", False); tp(330, 240, "TP8")

# ---- U2, the driver
box(BX1, BY1, BX2, BY2)
text(1370, 300, "U2 Pololu G2 24v13", 15, INK, "middle", "bold")
text(1370, 317, "H-bridge motor driver module", 12, GREY, "middle")
marker(1370, 345, 4)
for y, name in ((180, "VIN"), (240, "GND (power)"), (370, "DIR"), (450, "PWM")):
    text(BX1 + 8, y + 4, name, 12)
for y, name in ((180, "OUTA"), (240, "OUTB"), (420, "SLP")):
    text(BX2 - 8, y + 4, name, 12, INK, "end")
wire((BX2, 180), (RX, 180)); netlabel(1580, 172, "BRAKE_M+")
tp(1530, 180, "TP9", False); tp(1530, 240, "TP10")
term(RX, 180, "R", "J33.1", "BRAKE_M+", "actuator motor", note="positive here must retract (brake off)")
wire((BX2, 240), (RX, 240)); netlabel(1580, 232, "BRAKE_M-")
term(RX, 240, "R", "J33.2", "BRAKE_M-", "actuator motor")
# SLP pull-up
wire((BX2, 420), (1570, 420)); netlabel(1535, 438, "SLP")
res(1570, 350, 1570, 420, "R13 1k")
line(1560, 350, 1580, 350); text(1570, 344, "+3V3_SENS", 12, INK, "middle")
# unused pins
for y, name in ((520, "3V3"), (560, "VM")):
    text(BX2 - 8, y + 4, name, 12, INK, "end")
    wire((BX2, y), (BX2 + 25, y)); nc(BX2 + 25, y)
text(BX2 + 38, 544, "outputs of the module, not used", 11, GREY)
# bottom pins
for x, name in ((1280, "VREF"), (1380, "GND"), (1440, "FLT"), (1480, "CS")):
    text(x, BY2 - 8, name, 11, GREY, "middle")
res(1280, BY2, 1280, 700, "R7 22k"); gnd(1280, 700)
netlabel(1250, 640, "VREF")
marker(1218, 665, 5)
wire((1380, BY2), (1380, 640)); gnd(1380, 640)
text(1380, 668, "logic GND", 11, GREY, "middle")
text(1520, 640, "PGND and GND are joined only", 11, GREY); text(1520, 654, "inside the driver.", 11, GREY)

# ---- +5V and U1
term(LX, 295, "L", "J30.1", "+5V", "Core J13.1")
wire((LX, 295), (700, 295), (700, AY1)); netlabel(350, 287, "+5V")
dot(440, 295); cap(440, 295, 331, "C1 0.1µF"); gnd(440, 331)
tp(310, 295, "TP2", False)
box(AX1, AY1, AX2, AY2)
text(825, 425, "U1 74HCT157", 15, INK, "middle", "bold")
text(825, 442, "two-way selector, 4 channels", 11, GREY, "middle")
text(825, 456, "S low passes the I0 inputs, S high the I1 inputs", 11, GREY, "middle")
text(700, AY1 + 16, "16", 12, INK, "middle"); text(700, AY1 + 30, "VCC", 11, GREY, "middle")

# Teensy inputs and outputs to the driver
for y, net, jp, pi, ch, r, po, out, rs in ((370, "BRAKE_DIR", 5, 14, 4, "R2", 12, "DIR_DRV", "R15"),
                                       (490, "BRAKE_PWM", 4, 5, 2, "R1", 7, "PWM_DRV", "R14")):
    term(LX, y, "L", f"J30.{jp}", net, f"Core J13.{jp}")
    wire((LX, y), (515, y)); netlabel(350, y - 8, net)
    res(515, y, 585, y, f"{rs} 1k"); wire((585, y), (AX1, y))
    text(AX1 + 8, y + 4, f"{pi}  {ch}I0", 12)
    text(AX2 - 8, y + 4, f"{ch}Y  {po}", 12, INK, "end")
dot(500, 370); res(500, 370, 500, 440, "R2 10k"); gnd(500, 440)
dot(420, 490); res(420, 490, 420, 560, "R1 10k"); gnd(420, 560)
marker(300, 330, 2)
wire((AX2, 370), (BX1, 370)); netlabel(1145, 362, "DIR_DRV")
wire((AX2, 490), (1140, 490), (1140, 450), (BX1, 450)); netlabel(1190, 442, "PWM_DRV")
# spare outputs
for y, name in ((410, "1Y  4"), (430, "3Y  9")):
    text(AX2 - 8, y + 4, name, 12, INK, "end")
    wire((AX2, y), (AX2 + 22, y)); nc(AX2 + 22, y)
text(AX2 + 36, 424, "spare channels, open", 11, GREY)

# bottom pins of U1
OV = 640
for x, n, name in ((640, 13, "4I1"), (740, 3, "1I1"), (770, 2, "1I0"), (800, 6, "2I1"), (830, 1, "S")):
    wire((x, AY2), (x, OV))
    text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, name, 11, GREY, "middle")
GB = 590
for x, n, name in ((930, 15, "E"), (960, 10, "3I1"), (990, 11, "3I0"), (1020, 8, "GND")):
    wire((x, AY2), (x, GB))
    text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, name, 11, GREY, "middle")
line(930, GB, 1020, GB)
for x in (960, 990):
    dot(x, GB)
line(975, GB, 975, GB + 10); gnd(975, GB + 10)

# ---- override from M2
term(LX, OV, "L", "J31.2", "NEUTRAL", "Safety J42.2")
wire((LX, OV), (440, OV)); netlabel(350, OV - 8, "NEUTRAL"); dot(640, OV)
res(440, OV, 530, OV, "JP1 0Ω"); wire((530, OV), (640, OV)); netlabel(600, OV + 18, "NEUTRAL_B")
tp(300, OV, "TP6")
dot(560, OV); wire((560, OV), (560, 600), (540, 600))
res(440, 600, 540, 600, "R4 10k"); wire((440, 600), (440, 608)); gnd(440, 608)
diode_h(640, 740, OV, "D2")
wire((740, OV), (900, OV)); netlabel(865, OV - 8, "OVERRIDE")
for x in (740, 770, 800, 830, 870):
    dot(x, OV)
res(900, OV, 900, 710, "R5 10k"); gnd(900, 710)
wire((900, OV), (1090, OV)); dot(900, OV)
res(1090, OV, 1090, 710, "R6 1k"); led(1090, 710, 765, "#eab308", "D3 yellow, lit"); gnd(1090, 765)
text(1106, 760, "during an override", 13)
term(LX, 720, "L", "J31.1", "APPLY", "Safety J42.1")
wire((LX, 720), (560, 720)); netlabel(350, 712, "APPLY")
diode_h(560, 700, 720, "D1")
wire((700, 720), (870, 720), (870, OV))
dot(400, 720); res(400, 720, 400, 790, "R3 10k"); gnd(400, 790)
tp(300, 720, "TP5")
marker(780, 690, 3)
term(LX, 800, "L", "J31.3", "GND", "Safety J42.3")
wire((LX, 800), (300, 800), (300, 810)); gnd(300, 810)
tp(275, 800, "TP1", False)
text(322, 836, "every ground symbol. From Core (J30) has no ground pin: the logic return to M1 is through the driver and the PGND wire.", 11, GREY)

# ---- fault, right to left
Y = 930
wire((1440, BY2), (1440, Y), (LX, Y))
term(LX, Y, "L", "J30.6", "BRAKE_FAULT", "Core J13.6", LARR)
netlabel(450, Y - 8, "BRAKE_FAULT")
dot(700, Y); res(700, Y - 70, 700, Y, "R8 10k")
line(690, Y - 70, 710, Y - 70); text(700, Y - 76, "+3V3_SENS", 12, INK, "middle")
dot(950, Y)
led(950, Y - 55, Y, "#ef4444", "D4 red, lit while low (fault)")
res(950, Y - 120, 950, Y - 55, "R9 1k")
line(940, Y - 120, 960, Y - 120); text(950, Y - 126, "+3V3_SENS", 12, INK, "middle")
marker(1250, Y - 26, 6)

# ---- current sense
Y = 1040
wire((1480, BY2), (1480, Y), (870, Y))
netlabel(1100, Y - 8, "CS_RAW")
res(760, Y, 870, Y, "R10 10k")
wire((760, Y), (LX, Y))
term(LX, Y, "L", "J30.2", "BRAKE_CS", "Core J13.2", LARR)
netlabel(450, Y - 8, "BRAKE_CS")
dot(660, Y); cap(660, Y, Y + 50, "C3 0.1µF"); gnds(660, Y + 50)
marker(1250, Y - 26, 7)

# ---- position pot
Y = 1160
term(LX, Y, "L", "J30.7", "+3V3_SENS", "Core J13.7"); tp(330, Y, "TP3")
wire((LX, Y), (RX, Y)); netlabel(450, Y - 8, "+3V3_SENS")
text(560, Y + 16, "feeds every +3V3_SENS flag", 11, GREY)
term(RX, Y, "R", "J34.1", "+3V3_SENS", "pot, high end")
marker(1250, Y - 26, 8)
Y = 1220
term(RX, Y, "R", "J34.2", "POT_WIPER", "pot wiper", LARR)
wire((RX, Y), (870, Y))
res(760, Y, 870, Y, "R11 1k")
wire((760, Y), (LX, Y))
term(LX, Y, "L", "J30.3", "BRAKE_POT", "Core J13.3", LARR)
netlabel(450, Y - 8, "BRAKE_POT"); netlabel(1300, Y + 21, "POT_WIPER"); tp(330, Y, "TP4")
dot(1040, Y); res(1040, Y, 1040, Y + 70, "R12 1M"); gnds(1040, Y + 70)
dot(660, Y); cap(660, Y, Y + 50, "C4 0.1µF"); gnds(660, Y + 50)
wire((RX, 1290), (1560, 1290)); res(1460, 1290, 1560, 1290, "JP2 0Ω"); wire((1460, 1290), (1420, 1290), (1420, 1300)); gnd(1420, 1300)
netlabel(1610, 1282, "GND_S"); text(1180, 1312, "the only join of GND_S to GND", 11, GREY)
term(RX, 1290, "R", "J34.3", "GND_S", "pot, low end")

# ---- what each stage does
bx, by = 40, 1345
for i, t in enumerate((
    "What each stage does",
    "1. VM and PGND come from M1 on their own 16 AWG pair. C2 holds the supply up while the motor starts and reverses.",
    "2. BRAKE_PWM and BRAKE_DIR arrive from the Teensy at 3.3 V. R1 and R2 pull them low, so a Teensy in reset commands no drive. R14 and R15 limit what a fault at U1 can push back into the Teensy.",
    "3. APPLY and NEUTRAL from M2 are joined by D1 and D2 into OVERRIDE, U1's select. Low: the Teensy's PWM and DIR pass. High: PWM is held on",
    "    (it is OVERRIDE itself) and DIR is NEUTRAL, so APPLY extends the actuator and NEUTRAL retracts it. R3 to R5 hold all three low with M2 unplugged. D3 lights during an override.",
    "4. U2 switches VM onto the motor: DIR high makes OUTA positive. With PWM low it brakes the motor (both outputs low).",
    "5. R7 from VREF to ground sets the current limit. Limit in amps = (VREF - 0.05 V) / 0.04. 22 k is a placeholder, about 5 A.",
    "6. FLT pulls low on a fault. R8 pulls it up to 3.3 V for the Teensy, and D4 lights while it is low. R13 holds SLP high so the driver stays awake.",
    "7. CS gives 40 mV per amp plus about 50 mV. R10 keeps C3 off the pin itself, as Pololu asks.",
    "8. The pot runs from the sensor 3.3 V. Its wiper returns through R11 and C4. R12 pulls a broken wiper wire to 0 V, so a near-zero reading is a fault. The pot and both filter capacitors return on GND_S.",
)):
    text(bx, by + i * 19, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")
text(bx, by + 10 * 19 + 4, "Not drawn: H1-H4, M3 mounting holes, no electrical connection. JP1 and JP2 are 0 ohm 2512 resistors that carry a net over other tracks; rev B has no wire links.", 12, GREY)

finish()
