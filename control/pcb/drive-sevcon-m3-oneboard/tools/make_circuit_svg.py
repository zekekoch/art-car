#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of the one-board M3 Sevcon.

Hand-placed drawing for understanding the circuit. The KiCad schematic and
docs/netlist.net remain the reference; this file is not checked against them.
"""
import os

W, H = 1720, 1114 + 680
DY = 680          # the throttle and CAN drawing from rev A sits below the four channels
MOFF = [0]
o = []
INK = "#1d1d1f"
GREY = "#6b7280"
NET = "#0b5cad"
CHIP = "#fef9c3"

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
    """Teensy-side ground (net GND)."""
    line(x - 12, y, x + 12, y)
    line(x - 7, y + 5, x + 7, y + 5)
    line(x - 3, y + 10, x + 3, y + 10)

def ignd(x, y):
    """Isolated ground (net ISO_GND, battery negative): hollow triangle."""
    o.append(f'<polygon points="{x-11},{y} {x+11},{y} {x},{y+12}" fill="#fff" stroke="{INK}" stroke-width="2"/>')

def pwr(x, y, name):
    """Supply symbol: a bar above the point, with the rail's net name."""
    line(x, y, x, y - 22)
    line(x - 10, y - 22, x + 10, y - 22)
    text(x, y - 28, name, 12, NET, "middle", "bold")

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

def cap(x, y1, y2, val, polar=False):
    """Vertical capacitor from y1 (top) to y2, value printed beside it."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 4); line(x, m + 4, x, y2)
    line(x - 12, m - 4, x + 12, m - 4, 3); line(x - 12, m + 4, x + 12, m + 4, 3)
    if polar:
        text(x - 22, m - 8, "+", 13, INK, "middle")
    text(x + 18, m + 5, val, 13)

def led(x, y1, y2, colour, name):
    """Vertical LED, current flows downward."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="{colour}" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    text(x + 16, m + 5, name, 13)

def marker(x, y, n):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#f59e0b" stroke="{INK}" stroke-width="1.5"/>')
    text(x, y + 4.5, str(n + MOFF[0]), 12, INK, "middle", "bold")

def box(x1, y1, x2, y2):
    o.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="{CHIP}" stroke="{INK}" stroke-width="2.5"/>')

def term(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="{INK}" stroke-width="2"/>')

def term_l(x, y, pin, net, where):
    """Off-board connection on the left edge: label sits left of the terminal."""
    term(x, y)
    text(x - 12, y - 2, f"{pin}  {net}", 13, NET, "end", "bold")
    text(x - 12, y + 13, where, 11, GREY, "end")

def term_r(x, y, pin, net, where):
    term(x, y)
    text(x + 12, y - 2, f"{pin}  {net}", 13, NET, "start", "bold")
    text(x + 12, y + 13, where, 11, GREY, "start")

def pl(x, y, s):  text(x + 8, y + 4, s, 12)                       # pin label inside, left edge
def pr(x, y, s):  text(x - 8, y + 4, s, 12, INK, "end")           # right edge
def pt(x, y, s):  text(x, y + 16, s, 12, INK, "middle")           # top edge
def pb(x, y, s):  text(x, y - 8, s, 12, INK, "middle")            # bottom edge

def name_l(x, y, a, b):
    """Part name and description, right-aligned to x."""
    text(x, y, a, 13, INK, "end", "bold")
    text(x, y + 15, b, 11, GREY, "end")

def hop(x1, x2, y, xh):
    """Horizontal wire from x1 to x2 that hops over a vertical wire at xh."""
    o.append(f'<path d="M {x1} {y} L {xh-7} {y} A 7 7 0 0 1 {xh+7} {y} L {x2} {y}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>')

def andgate(x, y):
    """Two-input AND, inputs at y-12 and y+12 on the left edge x, output at (x+50, y)."""
    o.append(f'<path d="M {x} {y-22} L {x+26} {y-22} A 22 22 0 0 1 {x+26} {y+22} L {x} {y+22} Z" fill="{CHIP}" stroke="{INK}" stroke-width="2"/>')
    line(x + 48, y, x + 50, y)

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 36, "M3 Sevcon, one board (drive-sevcon-m3-oneboard): circuit", 20, INK, "start", "bold")
text(40, 58, "Signal flows left to right. Orange numbers match the list at top right. "
             "Top: the four PhotoMOS channels. Below: the isolated throttle DAC and optional CAN, as on rev A.", 12, GREY)

TX = 170            # left-edge terminals (J50)
BX = 560            # isolation barrier
B1, B2 = 470, 650   # the three parts that straddle it
JX = 1540           # right-edge terminals (J51)


# ================================================================ 1, 2: gated PhotoMOS channels
ROWS = [("FWD", "J60.4", "from M1 J11.4 (Teensy)", "U5 (1 of 2)", ("8", "7"), ("J63.1", "FWD_A", "to Sevcon pin 18"), None),
        ("REV", "J60.5", "from M1 J11.5 (Teensy)", "U5 (2 of 2)", ("6", "5"), ("J63.2", "REV_A", "to Sevcon pin 11"), None),
        ("FS1", "J60.6", "from M1 J11.6 (Teensy)", "U6 (1 of 2)", ("8", "7"), ("J63.3", "FS1_A", "to Sevcon pin 3"),
         ("J63.4", "FS1_RTN", "e-stop pole 1, then B1-")),
        ("SPARE_IN", "J65.1", "optional 0.1 in header", "U6 (2 of 2)", ("6", "5"), ("J63.5", "SPARE_A", "spare contact pair"),
         ("J63.6", "SPARE_B", "spare contact pair"))]
BUS, GX = 322, 340
PD = 250          # pull-down node
text(GX + 25, 122, "U4  74HCT08", 13, INK, "middle", "bold")
text(GX + 25, 137, "one AND gate per channel", 11, GREY, "middle")
for i, (ch, jp, src, pm, (o1, o2), ra, rb) in enumerate(ROWS):
    y = 190 + i * 110
    k = ch.split("_")[0]
    gi = ["1, 2", "4, 5", "9, 10", "12, 13"][i]; go = ["3", "6", "8", "11"][i]
    term_l(TX, y - 12, jp, ch, src)
    res(TX + 6, y - 12, 236, y - 12, "R1%d 10k" % i)
    dot(PD, y - 12); line(236, y - 12, PD, y - 12)
    res(PD, y - 12, PD, y + 52, "R1%d 100k" % (i + 5)); gnd(PD, y + 52)
    if i == 0:
        line(PD, y - 12, GX, y - 12)
    else:
        hop(PD, GX, y - 12, BUS)
    dot(BUS, y + 12); line(BUS, y + 12, GX, y + 12)
    andgate(GX, y)
    text(GX + 18, y + 38, "pins " + gi + " / " + go, 10, GREY, "middle")
    res(GX + 50, y, B1, y, "R2%d 390" % i)
    text(GX + 54, y + 18, "DRV_" + k, 11, NET, "start", "bold")
    # PhotoMOS: LED on the left, contact on the right
    box(B1, y - 30, B2, y + 45)
    text(BX, y - 38, pm + "  AQW210EHA", 13, INK, "middle", "bold")
    pl(B1, y, ("1" if o1 == "8" else "3") + "  A"); pl(B1, y + 28, ("2" if o1 == "8" else "4") + "  K")
    pr(B2, y, o1); pr(B2, y + 28, o2)
    text(B1 + 30, y + 15, "LED", 11, GREY); text(B2 - 30, y + 15, "contact", 11, GREY, "end")
    wire((B1, y + 28), (452, y + 28), (452, y + 54)); gnd(452, y + 54)
    wire((B2, y), (JX - 6, y)); term_r(JX, y, *ra)
    if rb:
        wire((B2, y + 28), (JX - 6, y + 28)); term_r(JX, y + 28, *rb)
    else:
        wire((B2, y + 28), (720, y + 28), (720, y + 40)); ignd(720, y + 40)
        text(732, y + 32, "to ISO_GND on the board", 11, GREY)
marker(GX + 25, 160, 1)
marker(B2 + 22, 160, 2)

# OK from M2, shared by all four B inputs
Y = 620
term_l(TX, Y, "J62.2", "M2_OK", "from M2 (next rev)")
res(TX + 6, Y, 236, Y, "R14 10k"); line(236, Y, PD, Y); dot(PD, Y)
res(PD, Y, PD, Y + 56, "R19 100k"); gnd(PD, Y + 56)
wire((PD, Y), (BUS, Y), (BUS, 202))
text(BUS + 6, Y - 8, "OK_G", 13, NET, "start", "bold")
text(BUS + 6, Y + 8, "pulled down at the gate: every channel is off unless M2 says OK", 11, GREY)

# U4 supply: the loop-gated 5 V, so the LED current still runs through the neutral switch and e-stop
Y = 712
term_l(TX, Y, "J62.1", "LOOP_5V", "from M2")
wire((TX + 6, Y), (410, Y))
dot(330, Y); cap(330, Y, 752, "C10 100n"); gnd(330, 752)
box(410, Y - 20, 490, Y + 20)
text(450, Y - 3, "U4", 12, INK, "middle", "bold"); text(450, Y + 12, "14 VCC, 7 GND", 10, GREY, "middle")
text(500, Y - 8, "LOOP_C, after the neutral switch and e-stop pole 2:", 11, GREY)
text(500, Y + 6, "opening either cuts every PhotoMOS LED. J62.3 is GND.", 11, GREY)

MOFF[0] = 2
o.append(f'<g transform="translate(0,{DY})">')
# ---- optional CAN outline (drawn first so everything else sits on top)
o.append(f'<rect x="20" y="664" width="{W-40}" height="360" fill="none" stroke="{GREY}" stroke-width="1.5" stroke-dasharray="10 6"/>')
text(34, 686, "optional: isolated CAN, for reading Sevcon telemetry", 13, GREY, "start", "bold")
text(34, 702, "Leave U3, C7, C8, R6, R7 and JP1 off otherwise.", 12, GREY)

# ================================================================ 1, 2: isolated supply
Y = 200
term_l(TX, Y, "J60.8", "+5V", "from M1 J11.8")
wire((TX + 6, Y), (B1, Y))
dot(320, Y); cap(320, Y, 258, "C1 4.7u"); gnd(320, 258)
term_l(TX, 270, "J60.1", "GND", "from M1 J11.1")
wire((TX + 6, 270), (235, 270), (235, 285)); gnd(235, 285)

box(B1, 150, B2, 270)
pl(B1, Y, "2  +Vin"); pr(B2, Y, "+Vo  4")
pb(510, 270, "1  GND"); pb(610, 270, "0V  3")
line(510, 270, 510, 290); gnd(510, 290)
line(610, 270, 610, 290); ignd(610, 290)
name_l(488, 300, "PS1  B0509S-1WR3", "isolated DC-DC, 5 V in, 9 V out, 1 W")
marker(B1 + 20, 132, 1)

wire((B2, Y), (970, Y))
text(660, Y - 10, "ISO_9V", 13, NET, "start", "bold")
dot(740, Y); cap(740, Y, 258, "C2 4.7u"); ignd(740, 258)
dot(830, Y); res(830, Y, 830, 260, "R1 680"); led(830, 260, 310, "#22c55e", "D1 green"); ignd(830, 310)
text(846, 305, "lit: isolated supply is up", 11, GREY)
text(846, 319, "about 10 mA, PS1's minimum", 11, GREY)

box(970, 165, 1090, 235)
pl(970, Y, "3  VI"); pr(1090, Y, "VO  1"); pb(1030, 235, "2  GND")
line(1030, 235, 1030, 290); ignd(1030, 290)
text(1030, 140, "U2  LP2950-5.0", 13, INK, "middle", "bold")
text(1030, 155, "5 V linear regulator", 11, GREY, "middle")
marker(956, 140, 2)

wire((1090, Y), (1240, Y))
dot(1150, Y); cap(1150, Y, 258, "C3 10u 16V", polar=True); ignd(1150, 258)
pwr(1240, Y, "ISO_5V")
text(1168, 290, "electrolytic or tantalum", 11, GREY)
text(1168, 304, "ISO_5V is 5.0 V: the DAC's reference", 11, GREY)

# ================================================================ 3: I2C isolator
SDA, SCL = 470, 530
box(B1, 420, B2, 580)
pt(510, 420, "1  VCC1"); pt(610, 420, "VCC2  8")
pl(B1, SDA, "2  SDA1"); pr(B2, SDA, "SDA2  7")
pl(B1, SCL, "3  SCL1"); pr(B2, SCL, "SCL2  6")
pb(510, 580, "4  GND1"); pb(610, 580, "GND2  5")
line(510, 580, 510, 600); gnd(510, 600)
line(610, 580, 610, 600); ignd(610, 600)
name_l(488, 612, "U1  ISO1540", "I2C isolator")
marker(B1 - 22, 404, 3)

term_l(TX, 350, "J60.7", "+3V3", "from M1 J11.7")
wire((TX + 6, 350), (510, 350), (510, 420))
dot(380, 350); cap(380, 350, 396, "C4 100n"); gnd(380, 396)
term_l(TX, SDA, "J60.2", "SDA", "from M1 J11.2")
wire((TX + 6, SDA), (B1, SDA))
term_l(TX, SCL, "J60.3", "SCL", "from M1 J11.3")
wire((TX + 6, SCL), (B1, SCL))
text(200, SCL + 22, "pull-ups for this side are on M1", 11, GREY)

wire((610, 420), (610, 385)); dot(610, 385); pwr(610, 385, "ISO_5V")
wire((610, 385), (700, 385)); cap(700, 385, 428, "C5 100n"); ignd(700, 428)

wire((B2, SDA), (1000, SDA))
wire((B2, SCL), (1000, SCL))
dot(800, SDA); res(800, 400, 800, 456, "R2 4.7k"); line(800, 456, 800, SDA); pwr(800, 400, "ISO_5V")
dot(890, SCL); res(890, 400, 890, 456, "R3 4.7k"); pwr(890, 400, "ISO_5V")
# R3 hops over ISO_SDA on its way down to ISO_SCL
o.append(f'<path d="M 890 456 L 890 {SDA-7} A 7 7 0 0 1 890 {SDA+7} L 890 {SCL}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>')
text(905, SDA - 8, "ISO_SDA", 13, NET, "start", "bold")
text(905, SCL - 8, "ISO_SCL", 13, NET, "start", "bold")

# ================================================================ 4: DAC breakout
A1L, A1R = 1000, 1160
box(A1L, 420, A1R, 600)
pt(1040, 420, "VDD")
pl(A1L, SDA, "SDA"); pl(A1L, SCL, "SCL"); pr(A1R, SDA, "VOUT")
pb(1040, 600, "A0"); pb(1120, 600, "GND")
wire((1040, 420), (1040, 400)); pwr(1040, 400, "ISO_5V")
line(1040, 600, 1040, 620); ignd(1040, 620)
line(1120, 600, 1120, 620); ignd(1120, 620)
text(1090, 558, "A1", 13, INK, "middle", "bold")
text(1090, 574, "MCP4725 breakout", 13, INK, "middle", "bold")
text(1140, 630, "A0 low: address 0x62 on Adafruit 935", 11, GREY)
text(1000, 652, "12-bit I2C DAC module; pin order assumed Adafruit 935", 11, GREY)
marker(A1R - 18, 404, 4)

# ================================================================ 5: output filter and pull-down
res(A1R, SDA, 1310, SDA, "R4 470")
text(A1R + 6, SDA + 20, "DAC_OUT", 13, NET, "start", "bold")
wire((1310, SDA), (JX - 6, SDA))
dot(1350, SDA); cap(1350, SDA, 530, "C6 100n"); ignd(1350, 530)
dot(1440, SDA); res(1440, SDA, 1440, 560, "R5 100k"); ignd(1440, 560)
term_r(JX, SDA, "J64.1", "THROTTLE", "to Sevcon pin 19")
marker(1395, SDA - 26, 5)
term_r(JX, 600, "J64.2", "ISO_GND", "to B1- (battery negative)")
wire((JX - 6, 600), (1500, 600), (1500, 615)); ignd(1500, 615)

# ================================================================ 6: optional CAN
o.append('<g transform="translate(0,24)">')   # the whole CAN section, moved down as one
CT, CR = 800, 880        # TXD / RXD rows
CH, CL = 800, 900        # CANH / CANL rows
box(B1, 740, B2, 950)
pt(510, 740, "1  VCC1"); pt(610, 740, "VCC2  8")
pl(B1, CT, "3  TXD"); pl(B1, CR, "2  RXD")
pr(B2, CH, "CANH  7"); pr(B2, CL, "CANL  6")
pb(510, 950, "4  GND1"); pb(610, 950, "GND2  5")
line(510, 950, 510, 965); gnd(510, 965)
line(610, 950, 610, 965); ignd(610, 965)
name_l(488, 968, "U3  ISO1050DUB", "isolated CAN transceiver")
marker(B1 - 30, 840, 6)

wire((510, 740), (510, 715)); dot(510, 715); pwr(510, 715, "+3V3")
wire((510, 715), (380, 715)); cap(380, 715, 758, "C7 100n"); gnd(380, 758)
term_l(TX, CT, "J61.2", "SEV_CAN_TX", "from M1 J14.2")
wire((TX + 6, CT), (B1, CT))
dot(280, CT); res(280, 730, 280, CT, "R7 10k"); pwr(280, 730, "+3V3")
term_l(TX, CR, "J61.1", "SEV_CAN_RX", "to M1 J14.1")
wire((TX + 6, CR), (B1, CR))
text(200, CR + 22, "R7 keeps the bus recessive while the Teensy resets", 11, GREY)

wire((610, 740), (610, 715)); dot(610, 715); pwr(610, 715, "ISO_5V")
wire((610, 715), (700, 715)); cap(700, 715, 758, "C8 100n"); ignd(700, 758)

wire((B2, CH), (JX - 6, CH))
wire((B2, CL), (JX - 6, CL))
term_r(JX, CH, "J64.3", "SEV_CANH", "to Sevcon pin 8")
term_r(JX, CL, "J64.4", "SEV_CANL", "to Sevcon pin 15")
dot(860, CH); res(860, CH, 860, 856, "R6 120")
# JP1: open solder jumper, two pads
line(860, 856, 860, 864)
for y in (864, 876):
    o.append(f'<rect x="851" y="{y}" width="18" height="8" fill="#fff" stroke="{INK}" stroke-width="2"/>')
line(860, 884, 860, CL); dot(860, CL)
text(876, 872, "JP1 CAN term", 13)
text(876, 887, "solder jumper, open; close only at the end of the bus", 11, GREY)
text(848, 862, "CAN_TERM", 13, NET, "end", "bold")
o.append("</g>")

# ================================================================ isolation barrier, over the three parts it passes through
o.append("</g>")
o.append(f'<line x1="{BX}" y1="84" x2="{BX}" y2="{1036 + DY}" stroke="#dc2626" stroke-width="2" stroke-dasharray="9 6"/>')
text(BX + 12, 104, "isolation: right side is at battery potential (ISO_GND = B1-)", 13, "#dc2626", "start", "bold")
text(BX - 12, 104, "Teensy side (GND)", 13, "#dc2626", "end", "bold")

# ================================================================ what each stage does
bx, by = 1100, 568
for i, t in enumerate((
    "What each stage does",
    "1. U4 ANDs each Teensy command with M2's OK. It runs",
    "    from LOOP_5V, so opening the loop cuts every LED.",
    "2. Each gate output drives a PhotoMOS LED through 390R;",
    "    the contact closes the Sevcon input to B1-.",
    "3. PS1 makes an isolated 9 V from M1's 5 V.",
    "    R1 and D1 give it its minimum load.",
    "4. U2 regulates the 9 V to 5.0 V (ISO_5V).",
    "5. U1 carries I2C across; R2 and R3 are the pull-ups",
    "    on the isolated side.",
    "6. A1 turns the I2C value into 0 to 5 V on DAC_OUT.",
    "7. R4 and C6 filter it. R5 holds THROTTLE at 0 V",
    "    whenever the isolated side has no power.",
    "8. Optional: U3 joins Teensy CAN3 to the Sevcon bus.",
)):
    text(bx + (17 if t.startswith(" ") else 0), by + i * 18, t.strip(), 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")

# ================================================================ legend
ly = 1054 + DY
gnd(52, ly - 6); text(74, ly + 4, "GND: Teensy-side ground, J60.1 and J62.3", 12)
ignd(52, ly + 24); text(74, ly + 38, "ISO_GND: isolated ground, tied to battery negative through J64.2", 12)
term(620, ly); text(634, ly + 4, "off-board connection: connector pin, net, where it goes", 12)
text(606, ly + 38, "H1 to H4: mounting holes, not connected", 12)
text(1010, ly + 4, "A gap well over 4 mm between the sides; no tracks under PS1, U1, U3, U5 or U6.", 12, GREY)

o.append("</svg>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "circuit.svg")
open(out, "w").write("\n".join(o))
print("wrote", os.path.normpath(out))
