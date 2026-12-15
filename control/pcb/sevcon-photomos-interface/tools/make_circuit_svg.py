#!/usr/bin/env python3
"""Draws docs/circuit.svg: a wired, readable schematic of the Sevcon PhotoMOS interface.

Hand-placed drawing for understanding the circuit. The KiCad schematic remains
the reference; this file is not checked against it.
"""
import os

W, H = 1400, 1040
o = []
INK = "#1d1d1f"
GREY = "#6b7280"
NET = "#0b5cad"
CHIP = "#fef9c3"
RED = "#dc2626"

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
    text(x, y - 28, "+5V", 12, NET, "middle", "bold")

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

def led(x, y1, y2, colour, name=None):
    """Vertical LED, current flows downward."""
    m = (y1 + y2) / 2
    line(x, y1, x, m - 10); line(x, m + 10, x, y2)
    o.append(f'<polygon points="{x-10},{m-10} {x+10},{m-10} {x},{m+10}" fill="{colour}" stroke="{INK}" stroke-width="2"/>')
    line(x - 10, m + 10, x + 10, m + 10)
    if name:
        text(x + 16, m + 5, name, 13)

def marker(x, y, n):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#f59e0b" stroke="{INK}" stroke-width="1.5"/>')
    text(x, y + 4.5, str(n), 12, INK, "middle", "bold")

def box(x1, y1, x2, y2):
    o.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="{CHIP}" stroke="{INK}" stroke-width="2.5"/>')

def term(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="{INK}" stroke-width="2"/>')

def term_l(x, y, pin, net, where):
    term(x, y)
    text(x - 12, y - 2, f"{pin}  {net}", 13, NET, "end", "bold")
    text(x - 12, y + 13, where, 11, GREY, "end")

def term_r(x, y, pin, net, where):
    term(x, y)
    text(x + 12, y - 2, f"{pin}  {net}", 13, NET, "start", "bold")
    text(x + 12, y + 13, where, 11, GREY, "start")

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 36, "M3 Sevcon, contact board (sevcon-photomos-interface rev A): circuit", 20, INK, "start", "bold")
text(40, 58, "Four identical channels, signal flows left to right. Orange numbers match the list at the bottom. "
             "\"From\" notes are the M3 wiring in drive-sevcon-m3-revA/README.md.", 12, GREY)

TX = 200                 # J1 terminals
UL, UR = 330, 470        # U1 ULN2003A
IX = 560                 # indicator LED column
PL, PR = 900, 1060       # PhotoMOS boxes
BX = 980                 # isolation barrier, through the middle of the PhotoMOS
JX = 1180                # J2 terminals
ROWS = [250, 430, 610, 790]

#        name     J1  in  out  Ra    Rind  Dind  PhotoMOS (ref, A, K, x_A, x_B)  J2a J2b  from          to A              to B
CH = [("FWD",   2,  1, 16, "R1", "R5", "D1", ("U2", 1, 2, 8, 7), 1, 2, "M1 J11.4", "Sevcon pin 18", "B1-"),
      ("REV",   3,  3, 14, "R2", "R6", "D2", ("U2", 3, 4, 6, 5), 3, 4, "M1 J11.5", "Sevcon pin 11", "B1-"),
      ("FS1",   4,  5, 12, "R3", "R7", "D3", ("U3", 1, 2, 8, 7), 5, 6, "M1 J11.6", "Sevcon pin 3",  "B1- through e-stop pole 1"),
      ("SPARE", 5,  7, 10, "R4", "R8", "D4", ("U3", 3, 4, 6, 5), 7, 8, "not connected", "spare contact", "spare contact")]

# ---- U1 ULN2003A
box(UL, 170, UR, 830)
text(400, 186, "9  COM", 12, INK, "middle")
text(400, 210, "U1  ULN2003A", 13, INK, "middle", "bold")
text(400, 225, "Darlington sink driver", 11, GREY, "middle")
text(400, 822, "8  GND", 12, INK, "middle")
line(400, 830, 400, 850); gnd(400, 850)
marker(UR + 6, 152, 2)

# supply and ground in
term_l(TX, 130, "J1.6", "+5V", "from M2 J41.1 (+5V_SAFE)")
text(306, 120, "must be 5 V, even with 3.3 V logic", 11, GREY)
wire((TX + 6, 130), (400, 130), (400, 170))
dot(290, 130); vcc(290, 130)
term_l(TX, 880, "J1.1", "GND", "from M1 J11.2")
wire((TX + 6, 880), (270, 880), (270, 895)); gnd(270, 895)

# unused channels 2, 4, 6: input to GND, output to +5V
for y, i, q in ((340, 2, 15), (520, 4, 13), (700, 6, 11)):
    text(UL + 8, y + 4, f"{i}  IN{i}", 12)
    text(UR - 8, y + 4, f"OUT{i}  {q}", 12, INK, "end")
    wire((UL, y), (300, y), (300, y + 14)); gnd(300, y + 14)
    line(UR, y, 500, y); vcc(500, y)
    text(400, y + 20, "unused", 11, GREY, "middle")

# ---- PhotoMOS packages, each holding two channels
for ref, y1, y2 in (("U2", 165, 460), ("U3", 525, 820)):
    box(PL, y1, PR, y2)
    text(BX + 12, y1 - 10, f"{ref}  AQW210EHA", 13, INK, "start", "bold")
    text(BX + 136, y1 - 10, "PhotoMOS relay, 2 channels", 11, GREY)

# ---- the four channels
for y, (ch, j1, pin_in, pin_out, ra, ri, di, (pm, pa, pk, pxa, pxb), ja, jb, src, to_a, to_b) in zip(ROWS, CH):
    ya = y - 50          # anode / x_A row; y is the cathode / x_B row
    # input
    term_l(TX, y, f"J1.{j1}", f"IN_{ch}", f"from {src}" if src[0] == "M" else src)
    wire((TX + 6, y), (UL, y))
    text(UL + 8, y + 4, f"{pin_in}  IN{(pin_in + 1) // 2 * 2 - 1}", 12)
    text(UR - 8, y + 4, f"OUT{pin_in}  {pin_out}", 12, INK, "end")
    # K_x: ULN output to the PhotoMOS LED cathode, with the indicator hanging off it
    wire((UR, y), (PL, y))
    text(720, y - 8, f"K_{ch}", 13, NET, "middle", "bold")
    dot(IX, y)
    led(IX, y - 44, y, "#22c55e", f"{di} 3 mm LED")
    res(IX, y - 104, IX, y - 44, f"{ri} 1k")
    vcc(IX, y - 104)
    text(IX - 12, y - 40, f"IND_{ch}", 11, NET, "end", "bold")
    # anode feed
    vcc(740, ya)
    res(740, ya, PL, ya, f"{ra} 390")
    text(PL - 8, ya + 17, f"A_{ch}", 11, NET, "end", "bold")
    # inside the PhotoMOS: LED on the left, contact on the right
    text(PL + 7, ya - 6, f"{pa}", 12); text(PL + 7, y - 6, f"{pk}", 12)
    wire((PL, ya), (940, ya)); wire((PL, y), (940, y))
    led(940, ya, y, "#ef4444")
    text(PR - 7, ya - 6, f"{pxa}", 12, INK, "end"); text(PR - 7, y - 6, f"{pxb}", 12, INK, "end")
    wire((PR, ya), (1020, ya), (1020, ya + 12)); wire((PR, y), (1020, y), (1020, y - 12))
    for cy in (ya + 12, y - 12):
        o.append(f'<circle cx="1020" cy="{cy}" r="4" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    line(1020, y - 16, 1007, ya + 16, 3)
    # contact out
    wire((PR, ya), (JX - 6, ya)); wire((PR, y), (JX - 6, y))
    term_r(JX, ya, f"J2.{ja}", f"{ch}_A", f"to {to_a}" if to_a[0] == "S" else to_a)
    term_r(JX, y, f"J2.{jb}", f"{ch}_B", f"to {to_b}" if to_b[0] == "B" else to_b)

# stage markers on the FWD channel
y = ROWS[0]
marker(250, y - 20, 1)
marker(IX - 30, y - 96, 3)
marker(790, y - 96, 4)
marker(1120, y - 25, 5)

# ---- isolation barrier, over the PhotoMOS packages
o.append(f'<line x1="{BX}" y1="84" x2="{BX}" y2="900" stroke="{RED}" stroke-width="2" stroke-dasharray="9 6"/>')
text(BX + 12, 104, "isolation — right side is at battery potential", 13, RED, "start", "bold")
text(BX - 12, 104, "logic side", 13, RED, "end", "bold")

# ---- what each stage does
bx, by = 40, 940
for i, t in enumerate((
    "What each stage does",
    "1. The controller drives an input HIGH to close that contact. 3.3 V or 5 V logic.",
    "2. U1 inverts: input HIGH pulls the output (K_x) low. An open or unpowered input reads as off.",
    "3. The green LED and its 1k light whenever the channel is commanded on.",
    "4. The 390 sets about 7 mA through the PhotoMOS LED, from +5V to the low K_x.",
    "5. Light closes the contact between x_A and x_B: an isolated dry contact, no polarity.",
)):
    text(bx, by + i * 18, t, 13 if i else 14, INK, "start", "bold" if i == 0 else "normal")

nx = 760
for i, t in enumerate((
    "Notes",
    "U1 channels 2, 4 and 6 are unused: inputs to GND, outputs to +5V.",
    "They carry +5V across the single-sided board; nothing flows in them.",
    "Run each J2 pair to the Sevcon as a twisted pair.",
    "H1 to H4: M3 mounting holes, not connected.",
)):
    text(nx, by + i * 18, t, 13 if i else 14, INK if i == 0 else GREY, "start", "bold" if i == 0 else "normal")

o.append("</svg>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "circuit.svg")
open(out, "w").write("\n".join(o))
print("wrote", os.path.normpath(out))
