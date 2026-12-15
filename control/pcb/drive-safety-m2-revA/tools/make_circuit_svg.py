#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of M2 Safety (ATtiny84).

Hand-placed drawing for understanding the circuit. The KiCad schematic and
docs/netlist.net remain the reference; this file is not checked against them.
"""
import os

W, H = 1500, 1010
o = []
INK = "#1d1d1f"
GREY = "#6b7280"
NET = "#0b5cad"

def line(x1, y1, x2, y2, w=2, c=INK):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')

def wire(*pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        line(a, b, c, d)

def dot(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{INK}"/>')

def text(x, y, s, size=13, c=INK, anchor="start", weight="normal"):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

def gnd(x, y):
    line(x - 12, y, x + 12, y)
    line(x - 7, y + 5, x + 7, y + 5)
    line(x - 3, y + 10, x + 3, y + 10)

def vcc(x, y):
    line(x, y, x, y - 22)
    line(x - 10, y - 22, x + 10, y - 22)
    text(x, y - 28, "+5V", 12, INK, "middle")

def res(x1, y1, x2, y2, val):
    """Axis-aligned resistor between two points, value printed beside it."""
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

def led(x, y1, y2, colour, name):
    """Vertical LED, current flows downward."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="{colour}" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    text(x + 16, m + 5, name, 12, GREY)

def marker(x, y, n):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#f59e0b" stroke="{INK}" stroke-width="1.5"/>')
    text(x, y + 4.5, str(n), 12, INK, "middle", "bold")

def netname(x, y, name, row):
    text(x, y, name, 13, NET, "middle", "bold")
    text(x, y + 14, row, 11, GREY, "middle")

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 36, "M2 Safety (ATtiny84): circuit", 20, INK, "start", "bold")
text(40, 58, "Orange numbers match the off-board markers on the breadboard drawing. Grey text is the breadboard strip for that signal.", 12, GREY)

Y = 150  # the loop runs along this line

# ---- loop: +5V -> fuse -> neutral switch -> e-stop -> Q2 -> +5V_SAFE
marker(50, Y, 1)
text(50, Y - 20, "+5V in", 12, INK, "middle")
wire((61, Y), (120, Y))
line(120, Y, 150, Y); line(210, Y, 300, Y)
o.append(f'<rect x="150" y="{Y-9}" width="60" height="18" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(150, Y, 210, Y, 1.5)
text(180, Y + 28, "100 mA fuse", 12, INK, "middle")
netname(255, Y - 24, "LOOP_A", "row 34 f-j")

# neutral switch (SPDT), drawn in drive
for cx, cy in ((300, Y), (380, Y), (380, Y + 60)):
    o.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(304, Y - 3, 376, Y - 10, 3)
text(340, Y - 44, "neutral switch", 13, INK, "middle", "bold")
text(340, Y - 29, "shown in drive", 11, GREY, "middle")
text(395, Y + 46, "closes in neutral", 11, GREY)
# NEUTRAL branch
wire((385, Y + 60), (500, Y + 60))
dot(440, Y + 60)
res(440, Y + 60, 440, Y + 150, "2.2k")
gnd(440, Y + 150)
marker(511, Y + 60, 5)
text(528, Y + 57, "NEUTRAL", 13, NET, "start", "bold")
text(528, Y + 71, "row 32 f-j", 11, GREY)
text(528, Y + 85, "to M1 and M5", 11, GREY)

# LOOP_B
wire((385, Y), (635, Y))
netname(480, Y - 24, "LOOP_B", "row 36 f-j")
dot(600, Y)

# e-stop
for cx in (640, 720):
    o.append(f'<circle cx="{cx}" cy="{Y}" r="5" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(644, Y - 8, 716, Y - 8, 3)
line(680, Y - 8, 680, Y - 22, 2)
line(668, Y - 22, 692, Y - 22, 3)
text(680, Y - 44, "e-stop pole 2", 13, INK, "middle", "bold")
text(680, Y - 30, "opens when pressed", 11, GREY, "middle")

# LOOP_C
wire((725, Y), (1100, Y))
netname(960, Y - 24, "LOOP_C", "row 38")
for x in (740, 800, 860, 1020):
    dot(x, Y)
res(800, Y, 800, Y + 100, "10k"); gnd(800, Y + 100)
res(860, Y, 860, Y + 80, "1k"); led(860, Y + 80, Y + 140, "#22c55e", "loop closed"); gnd(860, Y + 140)

# LOOP_B pull-down, placed left of the sense line
dot(600, Y + 70)
wire((600, Y + 70), (670, Y + 70))
res(670, Y + 70, 670, Y + 170, "10k"); gnd(670, Y + 170)

# Q2 PNP in the line
line(1115, Y + 22, 1165, Y + 22, 4)
line(1100, Y, 1125, Y + 22)
o.append(f'<polygon points="1125,{Y+22} 1111,{Y+17} 1119,{Y+8}" fill="{INK}"/>')
line(1155, Y + 22, 1180, Y)
line(1140, Y + 22, 1140, Y + 80)
text(1140, Y - 12, "2N3906", 13, INK, "middle", "bold")
res(1020, Y, 1020, Y + 80, "10k")
wire((1020, Y + 80), (1140, Y + 80))
dot(1140, Y + 80)
res(1140, Y + 80, 1140, Y + 200, "1k")

# Q1 NPN
qy = Y + 240
line(1115, qy - 22, 1115, qy + 22, 4)
line(1115, qy - 10, 1140, qy - 30); line(1140, qy - 30, 1140, qy - 40)
line(1115, qy + 10, 1140, qy + 30)
o.append(f'<polygon points="1140,{qy+30} 1126,{qy+27} 1133,{qy+17}" fill="{INK}"/>')
line(1140, qy + 30, 1140, qy + 70); gnd(1140, qy + 70)
text(1152, qy + 5, "2N3904", 13, INK, "start", "bold")
wire((1060, qy), (1115, qy))
dot(1060, qy)
res(1060, qy, 1060, qy + 100, "100k"); gnd(1060, qy + 100)
res(920, qy, 1060, qy, "4.7k")

# +5V_SAFE
wire((1180, Y), (1440, Y))
netname(1290, Y - 24, "+5V_SAFE", "row 40 a-e")
marker(1451, Y, 6)
text(1451, Y + 28, "to M3", 11, GREY, "middle")
for x in (1200, 1250, 1310, 1370):
    dot(x, Y)
res(1250, Y, 1250, Y + 100, "4.7k"); gnd(1250, Y + 100)
res(1310, Y, 1310, Y + 80, "1k"); led(1310, Y + 80, Y + 140, "#22c55e", "safe"); gnd(1310, Y + 140)
res(1370, Y, 1370, Y + 190, "1k")
wire((1370, Y + 190), (1429, Y + 190))
marker(1440, Y + 190, 4)
text(1440, Y + 216, "SAFE_OK", 13, NET, "middle", "bold")
text(1440, Y + 230, "to M1", 11, GREY, "middle")

# ---- chip
CX1, CX2, CY1, CY2 = 560, 800, 580, 900
o.append(f'<rect x="{CX1}" y="{CY1}" width="{CX2-CX1}" height="{CY2-CY1}" fill="#fef9c3" stroke="{INK}" stroke-width="2.5"/>')
text(700, CY2 + 22, "ATtiny84A", 17, INK, "start", "bold")
text(700, CY2 + 38, "DIP-14, notch toward row 63", 12, GREY)

def pin_l(y, n, name):
    text(CX1 + 8, y + 4, f"{n}  {name}", 12)
def pin_r(y, n, name):
    text(CX2 - 8, y + 4, f"{name}  {n}", 12, INK, "end")

# top pins: loop sensing
res(600, Y, 600, CY1, "10k"); text(600, CY1 + 16, "12", 12, INK, "middle"); text(600, CY1 + 30, "LOOP_B", 10, GREY, "middle")
res(740, Y, 740, CY1, "10k"); text(740, CY1 + 16, "13", 12, INK, "middle"); text(740, CY1 + 30, "LOOP_C", 10, GREY, "middle")

# right pins
pin_r(640, 10, "enable out")
wire((CX2, 640), (900, 640), (900, qy), (920, qy))
text(908, 520, "enable", 12, NET)
pin_r(680, 11, "+5V_SAFE sense")
wire((CX2, 680), (1200, 680), (1200, Y))
pin_r(740, 6, "APPLY out")
wire((CX2, 740), (1429, 740))
marker(1440, 740, 7)
text(1440, 766, "APPLY", 13, NET, "middle", "bold")
text(1440, 780, "to M5", 11, GREY, "middle")
dot(1290, 740)
res(1290, 740, 1290, 830, "1k"); led(1290, 830, 890, "#facc15", "applying"); gnd(1290, 890)
pin_r(800, 3, "heartbeat LED")
wire((CX2, 800), (1110, 800))
res(1110, 800, 1110, 880, "1k"); led(1110, 880, 940, "#22c55e", "heartbeat ok"); gnd(1110, 940)
pin_r(850, 2, "fault LED")
wire((CX2, 850), (950, 850))
res(950, 850, 950, 920, "1k"); led(950, 920, 970, "#ef4444", "fault"); gnd(950, 970)

# left pins
pin_l(640, 1, "+5V")
wire((CX1, 640), (440, 640)); vcc(440, 640)
dot(490, 640)
line(490, 640, 490, 655); line(478, 655, 502, 655, 3); line(478, 663, 502, 663, 3); line(490, 663, 490, 678); gnd(490, 678)
text(506, 673, "100n", 12)
pin_l(710, 5, "HEARTBEAT in")
wire((CX1, 710), (131, 710))
marker(120, 710, 3)
text(120, 690, "HEARTBEAT", 13, NET, "middle", "bold")
text(120, 736, "from M1, 100 Hz", 11, GREY, "middle")
text(250, 700, "row 22 a-e", 11, GREY, "middle")
dot(320, 710)
res(320, 710, 320, 800, "10k"); gnd(320, 800)
pin_l(780, 4, "RESET")
res(400, 780, CX1, 780, "10k")
vcc(400, 780)
for y, n, name, m in ((820, 7, "MOSI", 10), (845, 8, "MISO", 8), (870, 9, "SCK", 9)):
    pin_l(y, n, name)
    wire((CX1, y), (501, y)); marker(490, y, m)
text(440, 850, "programmer", 11, GREY, "middle")
text(680, CY2 - 10, "14  GND", 12, INK, "middle")
line(680, CY2, 680, CY2 + 25); gnd(680, CY2 + 25)
marker(60, 930, 2); text(78, 934, "GND in: every ground symbol", 12)

# ---- how to read it
bx, by = 40, 330
for i, t in enumerate((
    "How +5V_SAFE gets made",
    "1. 5 V goes out through the fuse and both switches.",
    "    Either switch opening removes it.",
    "2. The chip raises enable only while the heartbeat",
    "    is healthy and the loop reads closed.",
    "3. Enable turns on the 2N3904, which pulls the",
    "    2N3906 base low and lets the loop's 5 V through.",
    "4. If +5V_SAFE drops while in drive, the chip holds",
    "    APPLY high for 3 s.",
)):
    text(bx, by + i * 18, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")

o.append("</svg>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "circuit.svg")
open(out, "w").write("\n".join(o))
print("wrote", os.path.normpath(out))
