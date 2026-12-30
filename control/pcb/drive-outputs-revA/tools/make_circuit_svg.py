#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of the Outputs board.

Hand-placed drawing for understanding the circuit. The KiCad schematic and
docs/netlist.net remain the reference; this file is not checked against them.
"""
import os

o = []
late = []
INK = "#1d1d1f"
GREY = "#6b7280"
NET = "#0b5cad"
BAT = "#9a3412"          # battery side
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

def iso(x, y):
    """The battery side's ground, ISO_GND: Sevcon B-, never the board's own ground."""
    o.append(f'<polygon points="{x-10},{y} {x+10},{y} {x},{y+12}" fill="#fff" stroke="{BAT}" stroke-width="2"/>')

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

W, H = 2000, 2790
start(W, H, "Outputs board rev A: circuit",
      "Signals run left to right: the Logic board (through To Logic, J2) and the supplies are at the left, the actuator and the Sevcon at the right. "
      "Orange numbers match the list at the bottom. Yellow circles are the test pins.")
LX, RX = 250, 1660

def head(y, s):
    line(40, y - 24, W - 40, y - 24, 1, "#c9ccd1")
    text(40, y, s, 16, INK, "start", "bold")

def cap_g(x, y, h, val, g=gnd):
    """Capacitor from a rail at (x, y) to ground."""
    dot(x, y); cap(x, y, y + h, val); g(x, y + h)

# ================================================================ power
head(100, "Power")
Y = 180
term(LX, Y, "L", "J1.2", "+24V_IN", "24 V supply"); wire((LX, Y), (400, Y)); diode_h(400, 500, Y, "D1 MBR1045")
term(LX, Y + 70, "L", "J1.4", "+12V_IN", "12 V supply"); wire((LX, Y + 70), (400, Y + 70)); diode_h(400, 500, Y + 70, "D2 MBR1045")
wire((500, Y), (1230, Y)); wire((500, Y + 70), (560, Y + 70), (560, Y)); dot(560, Y)
netlabel(530, Y - 10, "VM"); marker(370, Y + 35, 1)
term(LX, Y + 130, "L", "J1.1, J1.3", "PGND", "supply return"); wire((LX, Y + 130), (300, Y + 130), (300, Y + 140)); gnd(300, Y + 140)
tp(620, Y, "TP507", False)
for x, v in ((690, "C1 470\u00b5F 50V"), (880, "C502 470\u00b5F 50V")):
    cap_g(x, Y, 60, v)
dot(1010, Y); line(1010, Y, 1010, Y + 60); o.append(f'<polygon points="1000,{Y+38} 1020,{Y+38} 1010,{Y+22}" fill="{INK}"/>'); line(1000, Y + 22, 1020, Y + 22)
gnd(1010, Y + 60); text(1026, Y + 36, "D3 SMBJ33A", 13)
cap_g(1130, Y, 60, "C2 10\u00b5F")
box(1230, Y - 30, 1420, Y + 50); text(1325, Y - 2, "U2 TSR 1-2450", 14, INK, "middle", "bold"); text(1325, Y + 15, "5 V, 1 A converter", 11, GREY, "middle")
wire((1325, Y + 50), (1325, Y + 62)); gnd(1325, Y + 62)
wire((1420, Y), (RX, Y)); netlabel(1450, Y - 8, "+5V"); cap_g(1480, Y, 60, "C3 10\u00b5F"); tp(1590, Y, "TP502", False); marker(1400, Y + 66, 2)
term(RX, Y, "R", "J2.4", "+5V", "Logic board, all of its 5 V")
# supply reading
dot(800, Y); wire((800, Y), (800, Y + 110)); res(800, Y + 110, 800, Y + 180, "R1 100k"); dot(800, Y + 190); line(800, Y + 180, 800, Y + 200)
res(800, Y + 200, 800, Y + 270, "R2 10k"); gnd(800, Y + 270)
wire((800, Y + 190), (RX, Y + 190)); netlabel(1000, Y + 182, "SUPPLY_SENSE"); marker(900, Y + 190, 3)
term(RX, Y + 190, "R", "J2.2", "SUPPLY_SENSE", "Teensy: VM / 11")
# 3.3 V
for i, (u, src_, c1, c2, out_, what) in enumerate((("U1", "+5V", "C4 1\u00b5F", "C5 1\u00b5F", "+3V3", "brake side: SLP, FLT and the fault LED"),
                                                 ("U3", "+5V", "C6 1\u00b5F", "C7 1\u00b5F", "+3V3_ISO", "U301's logic side"))):
    x0, y0 = 960 + i * 470, Y + 110
    pwr(x0, y0, src_); wire((x0, y0), (x0 + 100, y0)); cap_g(x0 + 30, y0, 34, c1)
    box(x0 + 100, y0 - 18, x0 + 200, y0 + 28); text(x0 + 150, y0 + 2, u, 13, INK, "middle", "bold"); text(x0 + 150, y0 + 18, "MCP1700", 11, GREY, "middle")
    wire((x0 + 200, y0), (x0 + 290, y0)); cap_g(x0 + 225, y0, 34, c2); text(x0 + 296, y0 + 4, out_, 13, NET, "start", "bold")
tp(1235, Y + 110, "TP503", False)

# ================================================================ brake
AY = 530
head(AY, "Brake")
AX1, AX2, AY1, AY2 = 665, 1080, AY + 50, AY + 330     # U501
BX1, BX2, BY1, BY2 = 1240, 1500, AY + 40, AY + 400    # U502
box(BX1, BY1, BX2, BY2)
text(1370, AY + 200, "U502 Pololu G2 24v13", 15, INK, "middle", "bold"); text(1370, AY + 217, "H-bridge motor driver module", 12, GREY, "middle"); marker(1370, AY + 245, 6)
pwr(1200, AY + 70, "VM"); wire((1200, AY + 70), (BX1, AY + 70)); wire((BX1, AY + 115), (1200, AY + 115), (1200, AY + 122)); gnd(1200, AY + 122)
text(1184, AY + 140, "PGND", 11, GREY, "end")
DY, PY_ = AY + 210, AY + 300
for y, n in ((AY + 70, "VIN"), (AY + 115, "GND (power)"), (DY, "DIR"), (PY_, "PWM")):
    text(BX1 + 8, y + 4, n, 12)
for y, n in ((AY + 70, "OUTA"), (AY + 130, "OUTB"), (AY + 300, "SLP"), (AY + 340, "3V3"), (AY + 370, "VM")):
    text(BX2 - 8, y + 4, n, 12, INK, "end")
wire((BX2, AY + 70), (RX, AY + 70)); netlabel(1610, AY + 62, "BRAKE_M+"); tp(1540, AY + 70, "TP509", False)
term(RX, AY + 70, "R", "J533.1", "BRAKE_M+", "actuator motor", note="positive here must retract (brake off)")
wire((BX2, AY + 130), (RX, AY + 130)); netlabel(1610, AY + 122, "BRAKE_M-"); tp(1540, AY + 130, "TP510")
term(RX, AY + 130, "R", "J533.2", "BRAKE_M-", "actuator motor")
wire((BX2, AY + 300), (1580, AY + 300)); res(1580, AY + 230, 1580, AY + 300, "R513 1k"); pwr(1580, AY + 230, "+3V3")
for y in (AY + 340, AY + 370):
    wire((BX2, y), (BX2 + 25, y)); nc(BX2 + 25, y)
text(BX2 + 38, AY + 359, "outputs of the module, not used", 11, GREY)
for x, n in ((1280, "VREF"), (1380, "GND"), (1440, "FLT"), (1480, "CS")):
    text(x, BY2 - 8, n, 11, GREY, "middle")
res(1280, BY2, 1280, BY2 + 70, "R507 22k"); gnd(1280, BY2 + 70); marker(1250, BY2 + 30, 7)
wire((1380, BY2), (1380, BY2 + 20)); gnd(1380, BY2 + 20)
# U501
box(AX1, AY1, AX2, AY2)
text(860, AY + 210, "U501 74HCT157", 15, INK, "middle", "bold")
text(860, AY + 227, "two-way selector: S low passes I0, S high passes I1", 11, GREY, "middle")
text(700, AY1 + 16, "16", 12, INK, "middle"); text(700, AY1 + 30, "VCC", 11, GREY, "middle"); pwr(700, AY1, "+5V")
wire((700, AY1 - 8), (540, AY1 - 8)); dot(700, AY1 - 8); cap(540, AY1 - 8, AY1 + 24, "C501 0.1\u00b5F"); gnd(540, AY1 + 24)
def teensy(y, net, jp, rs, rp, pin, node, target):
    term(LX, y, "L", jp, net, "Teensy"); wire((LX, y), (470, y)); netlabel(330, y - 8, net)
    res(470, y, 550, y, rs + " 1k"); wire((550, y), (AX1, y)); netlabel(596, y - 8, node); text(AX1 + 8, y + 4, pin, 12)
teensy(AY + 140, "BRAKE_DIR", "J2.7", "R515", "R502", "11  3I0", "DIR_IN", 0)
teensy(PY_ - 20, "BRAKE_PWM", "J2.5", "R514", "R501", "14  4I0", "PWM_IN", 0)
dot(570, AY + 140); res(570, AY + 140, 570, AY + 205, "R502 10k"); gnd(570, AY + 205)
dot(420, PY_ - 20); res(420, PY_ - 20, 420, PY_ + 45, "R501 10k"); gnd(420, PY_ + 45); marker(300, AY + 190, 4)
text(AX2 - 8, DY - 66, "3Y  9", 12, INK, "end"); wire((AX2, DY - 70), (1130, DY - 70), (1130, DY), (BX1, DY)); netlabel(1185, DY - 8, "DIR_DRV")
text(AX2 - 8, PY_ - 16, "4Y  12", 12, INK, "end"); wire((AX2, PY_ - 20), (1130, PY_ - 20), (1130, PY_), (BX1, PY_)); netlabel(1185, PY_ - 8, "PWM_DRV")
for y, n in ((AY + 180, "1Y  4"), (AY + 245, "2Y  7")):
    text(AX2 - 8, y + 4, n, 12, INK, "end"); wire((AX2, y), (AX2 + 16, y)); nc(AX2 + 16, y)
OV = AY + 430
for x, n, nm in ((690, 10, "3I1"), (820, 1, "S"), (860, 2, "1I0")):
    wire((x, AY2), (x, OV if n != 10 else OV - 40)); text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, nm, 11, GREY, "middle")
for x, n, nm in ((950, 13, "4I1"),):
    text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, nm, 11, GREY, "middle"); wire((x, AY2), (x, AY2 + 20)); line(x - 10, AY2 + 20, x + 10, AY2 + 20); text(x, AY2 + 34, "+5V", 12, INK, "middle")
for x, n, nm in ((1010, 15, "E"), (1050, 8, "GND")):
    text(x, AY2 - 22, str(n), 12, INK, "middle"); text(x, AY2 - 8, nm, 11, GREY, "middle"); wire((x, AY2), (x, AY2 + 14)); gnd(x, AY2 + 14)
text(945, AY2 + 60, "spare: 1I1 (3) on PWM_IN, 2I0 and 2I1 (5, 6) on DIR_IN", 11, GREY)
# override
term(LX, OV, "L", "J2.6", "NEUTRAL", "Safety"); wire((LX, OV), (560, OV)); netlabel(350, OV - 8, "NEUTRAL"); tp(300, OV, "TP506")
dot(430, OV); res(430, OV, 430, OV + 65, "R504 10k"); gnd(430, OV + 65)
dot(545, OV); wire((545, OV), (545, OV - 40), (570, OV - 40)); res(570, OV - 40, 650, OV - 40, "R517 1k"); wire((650, OV - 40), (690, OV - 40))
wire((560, OV), (740, OV)); diode_h(740, 800, OV, "D502"); wire((800, OV), (1100, OV)); netlabel(960, OV - 8, "OVERRIDE")
for x in (820, 860, 880, 1000):
    dot(x, OV)
res(1000, OV, 1000, OV + 65, "R505 10k"); gnd(1000, OV + 65)
res(1100, OV, 1100, OV + 60, "R506 1k"); led(1100, OV + 60, OV + 115, "#eab308", "D503 yellow, lit during an override"); gnd(1100, OV + 115)
AP = OV + 110
term(LX, AP, "L", "J2.8", "APPLY", "Safety"); wire((LX, AP), (700, AP)); netlabel(350, AP - 8, "APPLY"); tp(300, AP, "TP505")
dot(560, AP); res(560, AP, 560, AP + 60, "R503 10k"); gnd(560, AP + 60)
diode_h(700, 800, AP, "D501"); wire((800, AP), (880, AP), (880, OV)); marker(760, AP - 45, 5)
netlabel(735, OV - 48, "NEUTRAL_B")
# fault and current sense
FY = AP + 150
wire((1440, BY2), (1440, FY), (LX, FY)); term(LX, FY, "L", "J2.9", "BRAKE_FAULT", "Teensy", LARR)
o.append('<rect x="470" y="%d" width="80" height="4" fill="#fff"/>' % (FY - 2)); res(470, FY, 550, FY, "R516 1k"); netlabel(350, FY - 8, "BRAKE_FAULT"); netlabel(1300, FY - 8, "FLT")
dot(700, FY); res(700, FY - 60, 700, FY, "R508 10k"); pwr(700, FY - 60, "+3V3")
dot(1240, FY); led(1240, FY - 50, FY, "#ef4444", "D504 red, lit while low (fault)"); res(1240, FY - 105, 1240, FY - 50, "R509 1k"); pwr(1240, FY - 105, "+3V3"); marker(850, FY, 8)
CY = FY + 70
wire((1480, BY2), (1480, CY), (LX, CY)); term(LX, CY, "L", "J2.3", "BRAKE_CS", "Teensy", LARR)
o.append('<rect x="860" y="%d" width="80" height="4" fill="#fff"/>' % (CY - 2)); res(860, CY, 940, CY, "R510 10k"); netlabel(350, CY - 8, "BRAKE_CS"); netlabel(1200, CY - 8, "CS_RAW")
cap_g(660, CY, 45, "C503 0.1\u00b5F"); marker(1030, CY, 9)

# ================================================================ Sevcon switches
SY = CY + 130
head(SY, "Sevcon switches")
GX = 1290                                   # the isolation gap
term(LX, SY + 40, "L", "J2.10", "+5V_SAFE", "Safety", note="gone when Safety trips: every contact opens")
wire((LX, SY + 40), (900, SY + 40)); netlabel(440, SY + 32, "+5V_SAFE"); cap_g(620, SY + 40, 30, "C310 0.1\u00b5F"); marker(780, SY + 40, 10)
rows = (("FWD", "J2.15", 7, 10, "R320", "U305", "3", "4", "6", "5", "FWD_A", "J363.5", "ISO_GND", None),
        ("FS1", "J2.13", 5, 12, "R322", "U305", "1", "2", "8", "7", "FS1_A", "J363.3", "FS1_RTN", "J363.4"),
        ("REV", "J2.11", 3, 14, "R321", "U306", "3", "4", "5", "6", "REV_A", "J363.2", "ISO_GND", None),
        ("SPARE", "J365.1", 1, 16, "R323", "U306", "1", "2", "8", "7", "SPARE_A", "J366.1", "SPARE_B", "J366.2"))
S0 = SY + 130
box(560, S0 - 40, 760, S0 + 3 * 95 + 60); text(660, S0 - 20, "U304 ULN2003", 14, INK, "middle", "bold"); text(660, S0 - 5, "pulls each output low", 11, GREY, "middle")
wire((900, SY + 40), (900, S0 + 3 * 95 - 25))
for i, (n, jp, pi, po, r, u, la, lk, ca, cb, net, jo, back, jb) in enumerate(rows):
    y = S0 + i * 95 + 25
    if n == "SPARE":
        term(LX, y, "L", jp, "SPARE_IN", "spare command"); wire((LX, y), (370, y)); res(370, y, 460, y, "R334 1k"); wire((460, y), (560, y)); netlabel(510, y - 8, "SPARE")
    else:
        term(LX, y, "L", jp, n, "Teensy"); wire((LX, y), (560, y)); netlabel(400, y - 8, n)
    text(568, y + 4, str(pi), 12); text(752, y + 4, str(po), 12, INK, "end")
    yt = y - 50 + 0
    dot(900, yt) if i < 3 else None
    res(900, yt, 1000, yt, r + " 330"); wire((1000, yt), (1130, yt), (1130, yt + 8)); netlabel(1080, yt - 8, "A_" + n)
    led(1130, yt + 8, y, "#f3f4f6", ""); wire((760, y), (1130, y)); netlabel(960, y - 8, "K_" + n)
    text(1146, yt + 8, la, 11, GREY); text(1146, y + 2, lk, 11, GREY)
    # contact
    cx = 1440
    line(cx, yt + 4, cx, yt + 14, 2, BAT); line(cx, yt + 14, cx + 14, y - 12, 2, BAT); line(cx, y - 10, cx, y, 2, BAT)
    line(cx, yt + 4, RX, yt + 4, 2, BAT); term(RX, yt + 4, "R", jo, net, {"FWD": "Sevcon FWD input", "FS1": "Sevcon FS1 (seat switch)", "REV": "Sevcon REV input", "SPARE": "spare contact"}[n], LARR if False else RARR)
    if jb:
        line(cx, y, RX, y, 2, BAT); term(RX, y, "R", jb, back, "return")
    else:
        iso(cx, y)
    text(cx - 8, yt + 14, ca, 11, GREY, "end"); text(cx - 8, y, cb, 11, GREY, "end")
    o.append(f'<rect x="1100" y="{yt-22}" width="400" height="{y-yt+40}" fill="none" stroke="{INK}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    text(1220, y - 10, u, 13, INK, "middle", "bold")
text(660, S0 + 3 * 95 + 42, "9, 11, 13, 15: +5V_SAFE", 10, GREY, "middle"); text(660, S0 + 3 * 95 + 54, "2, 4, 6: open. 8: GND", 10, GREY, "middle")
wire((560, S0 + 3 * 95 + 45), (540, S0 + 3 * 95 + 45), (540, S0 + 3 * 95 + 52)); gnd(540, S0 + 3 * 95 + 52)
marker(1290, S0 + 5, 11)

# ================================================================ throttle
TY = S0 + 3 * 95 + 150
head(TY, "Throttle and the battery side's supply")
y = TY + 130
term(LX, y, "L", "J2.1", "THROTTLE_PWM", "Teensy"); wire((LX, y), (420, y)); netlabel(335, y - 8, "THROTTLE_PWM"); res(420, y, 510, y, "R333 1k"); wire((510, y), (640, y)); netlabel(575, y - 8, "PWM_ISO")
box(640, y - 50, 860, y + 60); text(750, y - 28, "U301 ISO7710F", 14, INK, "middle", "bold"); text(750, y - 12, "digital isolator", 11, GREY, "middle")
text(648, y + 4, "2", 12); text(852, y + 4, "6", 12, INK, "end"); text(700, y + 40, "1, 3: +3V3_ISO (C304)", 10, GREY, "middle"); text(700, y + 52, "4: GND", 10, GREY, "middle")
text(806, y + 40, "8: ISO_5V (C305)", 10, GREY, "middle"); text(806, y + 52, "5: ISO_GND", 10, GREY, "middle")
def bwire(*p):
    for (a, b), (c, d) in zip(p, p[1:]):
        line(a, b, c, d, 2, BAT)
bwire((860, y), (900, y)); res(900, y, 980, y, "R330 10k"); bwire((980, y), (1060, y)); dot(1020, y); cap(1020, y, y + 50, "C330 0.01\u00b5F"); iso(1020, y + 50)
res(1060, y, 1160, y, "R331 100k"); bwire((1160, y), (1330, y)); dot(1200, y); cap(1200, y, y + 50, "C331 0.001\u00b5F"); iso(1200, y + 50)
o.append(f'<polygon points="1330,{y-40} 1330,{y+30} 1400,{y-5}" fill="#fef9c3" stroke="{INK}" stroke-width="2.5"/>'); text(1350, y, "U307", 12, INK, "middle", "bold")
text(1300, y - 46, "MCP6002, follower (C332 0.1\u00b5F); its spare half is parked", 11, GREY)
bwire((1400, y - 5), (1440, y - 5)); dot(1412, y - 5); bwire((1412, y - 5), (1412, y + 45), (1318, y + 45), (1318, y + 18), (1330, y + 18))
res(1435, y - 5, 1495, y - 5, "R332 330"); bwire((1495, y - 5), (RX, y - 5)); dot(1515, y - 5); res(1515, y - 5, 1515, y + 60, "R305 100k"); iso(1515, y + 60)
dot(1620, y - 5); cap(1620, y - 5, y + 45, ""); iso(1620, y + 45); text(1632, y + 38, "C306 0.1\u00b5F", 13)
term(RX, y - 5, "R", "J363.1", "THROTTLE", "Sevcon throttle input"); marker(955, y - 42, 12)
BY = y + 225
line(RX, BY, RX, BY + 40, 2, BAT); line(RX - 40, BY + 20, RX, BY + 20, 2, BAT); iso(RX - 40, BY + 20)
term(RX, BY, "R", "J364.1", "ISO_GND", "Sevcon B\u2212 power terminal"); term(RX, BY + 40, "R", "J364.2", "ISO_GND", "e-stop, other end of FS1_RTN")
z = y + 180
pwr(420, z, "+5V"); wire((420, z), (640, z)); cap_g(500, z, 40, "C301 4.7\u00b5F")
box(640, z - 40, 860, z + 50); text(750, z - 10, "PS301 NME0509SC", 14, INK, "middle", "bold"); text(750, z + 8, "isolated 5 V to 9 V converter", 11, GREY, "middle")
text(648, z + 4, "2", 12); text(852, z + 4, "4", 12, INK, "end"); wire((680, z + 50), (680, z + 60)); gnd(680, z + 60); bwire((820, z + 50), (820, z + 60)); iso(820, z + 60); text(690, z + 46, "1", 11, GREY); text(812, z + 46, "3", 11, GREY, "end")
bwire((860, z), (1160, z)); netlabel(900, z - 8, "ISO_9V"); dot(950, z); cap(950, z, z + 40, "C302 4.7\u00b5F"); iso(950, z + 40)
dot(1060, z); res(1060, z, 1060, z + 50, "R301 680"); led(1060, z + 50, z + 100, "#22c55e", "D301 green, battery side up"); iso(1060, z + 100)
box(1160, z - 30, 1300, z + 30); text(1230, z - 4, "U302 LP2950", 13, INK, "middle", "bold"); text(1230, z + 12, "5.0 V regulator", 11, GREY, "middle"); bwire((1230, z + 30), (1230, z + 40)); iso(1230, z + 40)
bwire((1300, z), (1500, z)); dot(1360, z); cap(1360, z, z + 40, "C303 10\u00b5F"); iso(1360, z + 40); text(1508, z + 4, "ISO_5V", 13, NET, "start", "bold"); text(1570, z + 4, "to U301 and U307", 11, GREY); marker(1460, z, 13)
o.append(f'<line x1="750" y1="{y+66}" x2="750" y2="{z-46}" stroke="{BAT}" stroke-width="2" stroke-dasharray="3 6"/>')

# ---- what each stage does
bx, by = 40, z + 175
line(40, by - 26, W - 40, by - 26, 1, "#c9ccd1")
for i, t in enumerate((
    "What each stage does",
    "1. Either supply feeds VM through its own diode (D1, D2); the higher one carries the load. D3 clamps spikes. C1 and C502 hold VM up while the motor starts and reverses.",
    "2. U2 makes the 5 V for both boards. The Logic board's +5V arrives there through To Logic (J2 pin 4).",
    "3. R1 and R2 scale VM by 11 for the Teensy: 2.2 V at 24 V, 3.27 V at 36 V. Its 0.1 \u00b5F filter is on the Logic board.",
    "4. R501 and R502 hold the driver off while the Teensy resets. R514 and R515 limit what a fault at U501 can push back into the Teensy.",
    "5. APPLY and NEUTRAL are joined by D501 and D502 into OVERRIDE, U501's select. High: PWM is held on (+5V) and DIR is NEUTRAL, so APPLY extends the actuator and NEUTRAL retracts it.",
    "6. U502 switches VM onto the motor: DIR high makes OUTA positive. With PWM low it brakes the motor (both outputs low).",
    "7. R507 sets the current limit: (VREF \u2212 0.05 V) / 0.04 amps. 22 k is a placeholder, about 5 A.",
    "8. FLT pulls low on a fault; D504 lights while it is low. R516 protects the Teensy pin.",
    "9. CS gives 40 mV per amp plus about 50 mV. R510 keeps C503 off the pin itself, as Pololu asks.",
    "10. +5V_SAFE feeds only the relay LEDs. When Safety removes it, every contact opens whatever the Teensy commands.",
    "11. The PhotoMOS relays carry the switch contacts across the isolation gap. FWD and REV close to the battery side's ground; FS1 and the spare are floating contacts.",
    "12. The Teensy's 36.6 kHz PWM crosses U301, two filter stages turn it into 0 to 5 V, and U307 drives the Sevcon. U301's output goes low if its logic side loses power. Filter values are placeholders.",
    "13. PS301 and U302 make the battery side's own 5 V. Brown lines and triangles are the battery side: its ground is Sevcon B\u2212 and touches nothing on the logic side.",
)):
    text(bx, by + i * 19, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")
text(bx, by + 14 * 19 + 6, "0 \u03a9 jumpers (JP501 to JP510) carry a net over other tracks. They are not drawn: JP501, JP502, JP503, JP506, JP508, JP509 and JP510 join one ground (JP503 is where PGND meets it), JP505 +5V, JP504 +5V_SAFE, JP507 FLT.", 12, GREY)
finish()
