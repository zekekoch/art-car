#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of M1 Core.

Hand-placed drawing for understanding the circuit. The KiCad schematic and
docs/netlist.net remain the reference; this file is not checked against them.
"""
import os

W, H = 1600, 1300
o = []
INK, GREY, NET = "#1d1d1f", "#6b7280", "#0b5cad"

def line(x1, y1, x2, y2, w=2, c=INK, dash=None):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
def wire(*pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        line(a, b, c, d)
def dot(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{INK}"/>')
def text(x, y, s, size=13, c=INK, anchor="start", weight="normal"):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')
def gnd(x, y):
    line(x - 12, y, x + 12, y); line(x - 7, y + 5, x + 7, y + 5); line(x - 3, y + 10, x + 3, y + 10)
def vcc(x, y, label="+5V"):
    line(x, y, x, y - 22); line(x - 10, y - 22, x + 10, y - 22)
    text(x, y - 28, label, 12, INK, "middle")
def res(x1, y1, x2, y2, val):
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
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="{colour}" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    text(x + 15, m + 5, name, 12, GREY)
def diode_h(x1, x2, y, name):
    m = (x1 + x2) / 2
    line(x1, y, m - 10, y); line(m + 10, y, x2, y)
    o.append(f'<polygon points="{m-10},{y-10} {m-10},{y+10} {m+10},{y}" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    line(m + 10, y - 10, m + 10, y + 10)
    text(m, y - 16, name, 12, INK, "middle")
def diode_down(x, y1, y2, name):
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    text(x + 15, m + 5, name, 12)
def cap(x, y, val):
    """Capacitor hanging from (x, y) to ground."""
    line(x, y, x, y + 26); line(x - 11, y + 26, x + 11, y + 26, 3); line(x - 11, y + 34, x + 11, y + 34, 3)
    line(x, y + 34, x, y + 56); gnd(x, y + 56)
    text(x + 15, y + 35, val, 12)
def box(x1, y1, x2, y2, title, sub="", fill="#eef2ff"):
    o.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>')
    text((x1 + x2) / 2, (y1 + y2) / 2 + (0 if sub else 5), title, 13, INK, "middle", "bold")
    if sub: text((x1 + x2) / 2, (y1 + y2) / 2 + 16, sub, 11, GREY, "middle")
def marker(x, y, n):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#f59e0b" stroke="{INK}" stroke-width="1.5"/>')
    text(x, y + 4.5, str(n), 12, INK, "middle", "bold")

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 34, "M1 Core (Teensy 4.1): circuit", 20, INK, "start", "bold")
text(40, 54, "Orange numbers match the off-board markers on the breadboard drawing. The dashed box is the part left off the breadboard.", 12, GREY)

# ---- supply
YV = 130
o.append(f'<rect x="285" y="78" width="500" height="190" fill="none" stroke="{GREY}" stroke-width="1.5" stroke-dasharray="6 4" rx="6"/>')
text(293, 258, "input stage: not on the breadboard", 11, GREY)
marker(60, YV, 7); text(60, YV - 20, "+12V_IN", 13, NET, "middle", "bold"); text(60, YV + 28, "house battery", 11, GREY, "middle")
wire((71, YV), (310, YV)); diode_h(310, 380, YV, "MBR1045"); wire((380, YV), (630, YV))
marker(200, 210, 6); text(200, 190, "+24V_IN", 13, NET, "middle", "bold"); text(200, 238, "traction tap", 11, GREY, "middle")
wire((211, 210), (310, 210)); diode_h(310, 380, 210, "MBR1045"); wire((380, 210), (410, 210), (410, YV)); dot(410, YV)
text(432, YV - 34, "VM", 13, NET, "middle", "bold"); text(432, YV - 20, "also to M5", 11, GREY, "middle")
for x, v in ((460, "470u"), (520, "10u")):
    dot(x, YV); cap(x, YV, v)
dot(585, YV)                                         # surge clamp, cathode up
line(585, YV, 585, YV + 22); line(575, YV + 22, 595, YV + 22)
o.append(f'<polygon points="575,{YV+42} 595,{YV+42} 585,{YV+22}" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(585, YV + 42, 585, YV + 56); gnd(585, YV + 56); text(598, YV + 38, "33 V", 11); text(598, YV + 51, "clamp", 11)
box(630, YV - 26, 730, YV + 26, "TSR 1-2450", "to 5 V, 1 A")
line(680, YV + 26, 680, YV + 44); gnd(680, YV + 44)
wire((730, YV), (1250, YV))
text(990, YV - 12, "+5V  (also to M2, M3, M4, M5)", 13, NET, "middle", "bold")
dot(760, YV); cap(760, YV, "10u")
marker(815, YV, 1)
dot(850, YV); diode_down(850, YV, 330, "1N5817")
dot(905, YV); cap(905, YV, "1u")
dot(960, YV); wire((960, YV), (960, 235), (1000, 235))
box(1000, 210, 1110, 260, "MCP1700", "3.3 V")
line(1055, 260, 1055, 274); gnd(1055, 274)
wire((1110, 235), (1329, 235)); dot(1170, 235); cap(1170, 235, "1u")
marker(1340, 235, 10); text(1358, 232, "+3V3_SENS", 13, NET, "start", "bold"); text(1358, 247, "pot supply, M4 and M5", 11, GREY)
o.append(f'<rect x="1250" y="{YV-9}" width="60" height="18" fill="#fff" stroke="{INK}" stroke-width="2"/>'); line(1250, YV, 1310, YV, 1.5)
text(1280, YV + 26, "500 mA fuse", 12, INK, "middle")
wire((1310, YV), (1409, YV)); marker(1420, YV, 15)
text(1438, YV - 3, "+5V_CTRL", 13, NET, "start", "bold"); text(1438, YV + 12, "to control box", 11, GREY)

# ---- Teensy
TX1, TX2, TY1, TY2 = 620, 900, 330, 1080
o.append(f'<rect x="{TX1}" y="{TY1}" width="{TX2-TX1}" height="{TY2-TY1}" fill="#dcfce7" stroke="{INK}" stroke-width="2.5"/>')
text(760, 500, "Teensy 4.1", 20, INK, "middle", "bold")
text(760, 518, "numbers are Teensy pin numbers", 11, GREY, "middle")
text(850, TY1 + 16, "VIN", 12, INK, "middle")
def pl(y, s): text(TX1 + 8, y + 4, s, 12)
def pr(y, s): text(TX2 - 8, y + 4, s, 12, INK, "end")

# supply sense
dot(110, YV); res(110, YV, 110, 560, "100k"); dot(110, 560)
res(110, 560, 110, 650, "22k"); gnd(110, 650)
wire((110, 560), (TX1, 560)); dot(170, 560); cap(170, 560, "100n"); pl(560, "20 / A6   12 V sense")
dot(260, 210); res(260, 210, 260, 420, "100k"); dot(260, 420)
res(260, 420, 260, 510, "10k"); gnd(260, 510)
wire((260, 420), (TX1, 420)); dot(320, 420); cap(320, 420, "100n"); pl(420, "17 / A3   24 V sense")

# M2 signals
for y, n, name, pin in ((700, 4, "SAFE_OK", "32   SAFE_OK"), (840, 5, "NEUTRAL", "33   NEUTRAL")):
    marker(60, y, n); text(60, y - 20, name, 13, NET, "middle", "bold"); text(60, y + 28, "from M2, 5 V", 11, GREY, "middle")
    wire((71, y), (100, y)); res(100, y, 240, y, "10k"); wire((240, y), (TX1, y))
    dot(300, y); res(300, y, 300, y + 90, "18k"); gnd(300, y + 90); pl(y, pin)
    text(460, y - 8, "3.2 V here", 11, GREY, "middle")
marker(60, 980, 3); text(60, 960, "HEARTBEAT", 13, NET, "middle", "bold"); text(60, 1008, "to M2, 100 Hz", 11, GREY, "middle")
wire((71, 980), (TX1, 980)); pl(980, "28   HEARTBEAT out")

# CAN to the control box
wire((TX2, 370), (1180, 370)); pr(370, "CAN TX   22")
wire((TX2, 450), (1180, 450)); pr(450, "CAN RX   23")
box(1180, 340, 1300, 480, "SN65HVD230", "CAN transceiver")
vcc(1240, 340, "3V3")
line(1210, 480, 1210, 496); gnd(1210, 496)
res(1270, 480, 1270, 560, "10k"); gnd(1270, 560)
wire((1300, 370), (1469, 370)); wire((1300, 450), (1469, 450))
marker(1480, 370, 13); text(1498, 367, "CANH", 13, NET, "start", "bold"); text(1498, 382, "control box", 11, GREY)
marker(1480, 450, 14); text(1498, 447, "CANL", 13, NET, "start", "bold"); text(1498, 462, "control box", 11, GREY)
dot(1380, 370); dot(1380, 450)
line(1380, 370, 1380, 378); o.append(f'<rect x="1373" y="378" width="14" height="36" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(1380, 414, 1380, 420); line(1380, 440, 1380, 450)
for cy in (424, 436):
    o.append(f'<circle cx="1380" cy="{cy}" r="4" fill="#fff" stroke="{INK}" stroke-width="2"/>')
text(1393, 400, "120", 13); text(1393, 434, "link", 11, GREY)

# module groups on the right edge
def group(y0, names, title, sub):
    for k, s in enumerate(names):
        y = y0 + 26 * k
        wire((TX2, y), (1092, y)); pr(y, s)
    ya, yb = y0 - 9, y0 + 26 * (len(names) - 1) + 9
    line(1100, ya, 1100, yb, 3, GREY)
    text(1114, (ya + yb) / 2, title, 13, NET, "start", "bold"); text(1114, (ya + yb) / 2 + 15, sub, 11, GREY)
group(580, ["SDA   18", "SCL   19", "FWD   2", "REV   3", "FS1   4", "Sevcon CAN TX   31", "Sevcon CAN RX   30"], "to M3 Sevcon", "J11 and J14: contacts, throttle DAC, optional CAN")
res(960, 580, 960, 500, "4.7k"); vcc(960, 500, "3V3"); dot(960, 580)
res(1020, 606, 1020, 500, "4.7k"); vcc(1020, 500, "3V3"); dot(1020, 606)
marker(1088, 580, 8); marker(1088, 606, 9)
group(780, ["STEP   6", "DIR   7", "ENA   8", "ALARM   9", "INPOS   10", "steering pot   27 / A13"], "to M4 Steering", "J12: stepper driver and angle pot")
group(950, ["brake PWM   11", "brake DIR   12", "brake FAULT   24", "brake current   14 / A0", "brake pot   15 / A1"], "to M5 Brake", "J13: H-bridge and position pot")

# bottom edge: ground, lights link
text(640, TY2 - 8, "GND", 11, INK, "middle"); line(640, TY2, 640, TY2 + 20); gnd(640, TY2 + 20)
text(886, TY2 - 8, "29", 12, INK, "middle")
wire((886, TY2), (886, 1200)); res(886, 1200, 1040, 1200, "1k")
line(1055, 1178, 1055, 1222, 4); line(1040, 1200, 1055, 1200)
line(1055, 1190, 1080, 1170); line(1080, 1170, 1080, 1150)
line(1055, 1210, 1080, 1230); o.append(f'<polygon points="1080,1230 1066,1227 1073,1217" fill="{INK}"/>')
line(1080, 1230, 1080, 1256); gnd(1080, 1256)
text(1092, 1206, "2N3904", 13, INK, "start", "bold")
wire((1080, 1150), (1309, 1150)); marker(1320, 1150, 12)
text(1338, 1147, "LIGHTS_TX_N", 13, NET, "start", "bold"); text(1338, 1162, "lights board", 11, GREY)
vcc(1130, 1110); res(1130, 1110, 1260, 1110, "330"); wire((1260, 1110), (1309, 1110)); marker(1320, 1110, 11)
text(1338, 1107, "LIGHTS_TX_P", 13, NET, "start", "bold"); text(1338, 1122, "lights board", 11, GREY)

marker(60, 1240, 2); text(78, 1244, "GND in: every ground symbol", 12)
for i, t in enumerate((
    "Reading it",
    "Power comes in top left; either battery feeds VM through its own diode.",
    "Every 5 V signal reaching the Teensy goes through a resistor pair first.",
    "Signals on the right edge leave for another module with no parts in between.",
)):
    text(40, 1110 + i * 18, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")

o.append("</svg>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "circuit.svg")
open(out, "w").write("\n".join(o))
print("wrote", os.path.normpath(out))
