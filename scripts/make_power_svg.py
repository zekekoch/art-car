#!/usr/bin/env python3
"""Draws diagrams/power-wiring.svg: the base vehicle's power system as walked
through on 28 Oct 2026 (base vehicle/walkthrough). Hand-placed; edit the
tables below and re-run. Plain SVG attributes only so it opens in Illustrator."""
import os
W, H = 1560, 900
INK, GREY = "#1d1d1f", "#6b7280"
V48, V24, V12, AC = "#b3261e", "#c2610c", "#0b5cad", "#6d28d9"
o = []
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size=13, c=INK, anchor="start", weight="normal"):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>')
def box(x, y, w, h, title, lines=(), fill="#f2efe9", n=None):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{INK}" stroke-width="1.5"/>')
    text(x + 10, y + 20, title, 13.5, INK, "start", "bold")
    for i, l in enumerate(lines):
        text(x + 10, y + 37 + 15 * i, l, 11.5, GREY)
    if n:
        o.append(f'<circle cx="{x+w-2}" cy="{y+2}" r="11" fill="#ffffff" stroke="{INK}" stroke-width="1.2"/>')
        text(x + w - 2, y + 6, str(n), 10.5, INK, "middle", "bold")
def wire(c, *pts, w=3, dash=None):
    d = " ".join(f"{x},{y}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<polyline points="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{da}/>')
def bus(c, x1, y1, x2, y2, label, lx, ly):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="9" stroke-linecap="round"/>')
    text(lx, ly, label, 14, c, "start", "bold")

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 36, "Base vehicle power system, as received", 20, INK, "start", "bold")
text(40, 58, "Positive side only; every return goes to its own battery negative. Circled numbers are the component numbers in the walkthrough. Drawn from the 28 Oct 2026 walkthrough, not traced wire by wire.", 12, GREY)

# 48 V source chain
box(40, 90, 200, 76, "Main pack, 16S LiFePO4", ["51.2 V nominal, 58.4 V full", "capacity: read a cell label"], "#fbe9e7", 5)
box(40, 186, 200, 60, "Main BMS + smart shunt", ["Bluetooth app; models unread"], "#f2efe9", 8)
wire(GREY, (140, 166), (140, 186), w=1.5, dash="4 3")
box(290, 90, 150, 76, "Disconnect switches", ["one lever each side;", "toward the driver = on"], n=12)
box(490, 90, 130, 76, "Main fuse", ["about 250 A;", "carry a spare"], n=14)
wire(V48, (240, 128), (290, 128)); wire(V48, (440, 128), (490, 128)); wire(V48, (620, 128), (680, 128))
bus(V48, 680, 80, 680, 640, "48 V bus", 640, 664)
text(640, 680, "(51–58 V)", 11.5, GREY)

# 48 V loads
box(760, 92, 150, 72, "Line contactor", ["closed by the Gen4", "when the key is on"], n=15)
box(960, 92, 180, 72, "Sevcon Gen4 DC", ["sep-ex motor controller", "CAN node 1, 500 kbit/s"], "#fbe9e7", 17)
box(1190, 92, 200, 72, "Traction motor", ["Taylor-Dunn sep-ex DC:", "armature + field"], n=21)
wire(V48, (680, 128), (760, 128)); wire(V48, (910, 128), (960, 128)); wire(V48, (1140, 128), (1190, 128))
box(1420, 92, 110, 72, "Key switch", ["48 V to the", "Gen4 key input"], n=27)
wire(GREY, (1475, 92), (1475, 74), (1050, 74), (1050, 92), w=1.5, dash="5 4")
text(1060, 69, "key on → Gen4 wakes → pulls in the contactor", 11.5, GREY)

box(760, 190, 190, 60, "CL86T steering driver", ["closed-loop stepper driver"], n=18)
box(1000, 190, 180, 60, "Steering stepper", ["on the worm gearbox"], n=2)
wire(V48, (680, 220), (760, 220)); wire(INK, (950, 220), (1000, 220), w=2)
box(760, 270, 190, 60, "Charger, 58.4 V", ["120 V AC in"], n=26)
wire(V48, (680, 300), (760, 300)); wire(AC, (950, 300), (1000, 300)); text(1008, 304, "from shore / generator", 12, AC)
box(760, 350, 190, 60, "Inverter, 3000 W", ["WZRELB pure sine"], n=23)
wire(V48, (680, 380), (760, 380)); wire(AC, (950, 380), (1000, 380)); text(1008, 384, "120 V AC out for camp", 12, AC)

# 24 V
box(760, 430, 190, 60, "Orion-Tr 48 → 24 V", ["isolated; rating unread"], "#fdf0e3", 11)
wire(V48, (680, 460), (760, 460)); wire(V24, (950, 460), (1000, 460))
bus(V24, 1000, 460, 1530, 460, "24 V bus", 1000, 446)
for i, (t, l, n) in enumerate([("Brake driver", ["MDD10A today,", "M5 later"], 30), ("Logic converter", ["24 → 12 V, feeds", "the Arduino Mega"], 28), ("Drive board M1", ["J1 +24V_IN,", "inline 10 A fuse"], None), ("LED feeds", ["as wired by", "the builder"], None)]):
    x = 1000 + i * 134
    box(x, 500, 124, 66, t, l, "#fdf0e3", n); wire(V24, (x + 62, 460), (x + 62, 500))

# 12 V
box(760, 590, 190, 64, "Orion-Tr 48|12-20", ["isolated, 240 W / 20 A;", "remote on/off = reserve"], "#e6eef8", 10)
wire(V48, (680, 620), (760, 620)); wire(V12, (855, 654), (855, 700))
box(40, 640, 200, 76, "House battery, 4S LiFePO4", ["12.8 V nominal,", "own BMS"], "#e6eef8", 6)
box(290, 640, 130, 76, "12 V fuse", ["250 A"], n=7)
wire(V12, (240, 678), (290, 678)); wire(V12, (420, 678), (500, 678), (500, 700))
bus(V12, 480, 700, 1530, 700, "12 V bus", 480, 730)
for i, (t, l, n) in enumerate([("Stereo amplifier", ["car-audio amp"], 25), ("LED converter", ["finned unit, tag “38”;", "check its label"], 24), ("Drive board M1", ["J1 +12V_IN,", "inline 10 A fuse"], None), ("LED feeds", ["12 V strings"], None)]):
    x = 1000 + i * 134
    box(x, 740, 124, 66, t, l, "#e6eef8", n); wire(V12, (x + 62, 700), (x + 62, 740))

# legend and notes
text(40, 300, "Legend", 14, INK, "start", "bold")
for i, (c, s) in enumerate([(V48, "48 V traction bus (pack voltage)"), (V24, "24 V bus"), (V12, "12 V bus"), (AC, "120 V AC")]):
    o.append(f'<line x1="40" y1="{322+i*22}" x2="90" y2="{322+i*22}" stroke="{c}" stroke-width="4"/>'); text(100, 326 + i * 22, s, 12.5)
text(40, 430, "Start-up order", 14, INK, "start", "bold")
for i, s in enumerate(["1. Battery disconnect on (lever toward the driver).", "2. Key on: the line contactor clicks.", "3. Choose a direction, then FS1, then throttle."]):
    text(40, 452 + i * 19, s, 12.5)
text(40, 530, "Not yet read off the car", 14, INK, "start", "bold")
for i, s in enumerate(["Cell capacity (Ah) · BMS and shunt models · main fuse type", "Orion 48→24 V rating · what converter “38” is", "Whether the Gen4 pre-charges before closing the contactor"]):
    text(40, 552 + i * 19, s, 12.5, GREY)
text(40, 860, "The Orion converters are isolated: the 48 V pack negative, the 24 V return and the 12 V house negative are separate until something joins them. The drive board joins 24 V and 12 V returns at M1 J1.", 12, GREY)
o.append("</svg>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "diagrams", "power-wiring.svg")
open(out, "w").write("\n".join(o) + "\n"); print("wrote", os.path.normpath(out))
