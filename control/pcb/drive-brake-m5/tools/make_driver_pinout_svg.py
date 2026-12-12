#!/usr/bin/env python3
"""Draw the Pololu G2 driver's pins as it sits on M5, seen from the top, with what each pin connects to.

Writes docs/driver-pinout.svg. Pin positions come from tools/pololu_g2.py and the driver's placement in
tools/placement.py (VM pin at PX, PY, rotated 180 degrees); pin-to-net from docs/netlist.net. Check the
netlist column against docs/netlist.net after any change to the schematic.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pololu_g2 import POLOLU_PINS, POLOLU_W, POLOLU_L  # noqa: E402
import re  # noqa: E402

# What each driver pin is on M5 (net, then where it goes), from docs/netlist.net.
WHERE = {
    "VM": ("not used", "driver's own VM output"),
    "3V3": ("not used", "driver's own 3.3 V output"),
    "CS": ("CS_RAW", "R10 and C3 to BRAKE_CS, From Core (J30 pin 2)"),
    "FLT": ("BRAKE_FAULT", "From Core (J30 pin 6), R8 pull-up, fault LED (D4)"),
    "SLP": ("SLP", "R13 (1 k) up to +3V3_SENS: awake"),
    "PWM": ("PWM_DRV", "override mux (U1 pin 7)"),
    "DIR": ("DIR_DRV", "override mux (U1 pin 12)"),
    "GNDL": ("GND", "logic ground, joined to PGND inside the driver"),
    "VREF": ("VREF", "R7 (22 k) to GND: current limit"),
    "VIN": ("VM", "From Core power (J32 pin 1, lower pole)"),
    "OUTA": ("BRAKE_M+", "To actuator motor (J33 pin 1)"),
    "OUTB": ("BRAKE_M−", "To actuator motor (J33 pin 2)"),
    "GND": ("PGND", "From Core power (J32 pin 2, upper pole)"),
}
COLOUR = {"VM": "#999", "3V3": "#999", "VIN": "#d6332b", "OUTA": "#d6332b", "OUTB": "#d6332b",
          "GND": "#4a4a4a", "GNDL": "#4a4a4a", "VREF": "#8a56c2", "CS": "#8a56c2", "FLT": "#8a56c2",
          "SLP": "#8a56c2", "PWM": "#8a56c2", "DIR": "#8a56c2"}
LABEL = {"GNDL": "GND"}

# placement.py needs KiCad's pcbnew to import, so read the driver's placement from its text
_pl = open(os.path.join(HERE, "placement.py")).read()
px, py = map(float, re.search(r"^PX, PY = ([\d.]+), ([\d.]+)", _pl, re.M).groups())
assert re.search(r'"U2": \(PX, PY, 180\)', _pl), "the drawing assumes the driver is rotated 180 degrees"
x0p, y0p = POLOLU_PINS[0][1], POLOLU_PINS[0][2]


def board_xy(x, y):
    """Driver coordinates (mm) to M5 top-view coordinates (mm): rotated 180 degrees about the VM pin."""
    return px - (x - x0p), py - (y - y0p)


S = 14.0                        # px per mm
ox_mm, oy_mm = board_xy(POLOLU_W, POLOLU_L)       # top-left corner of the driver outline on M5
ox_mm, oy_mm = ox_mm + x0p, oy_mm + y0p
MX, MY = 330, 240               # margin round the outline, px


def sx(x):
    return MX + (x - ox_mm) * S


def sy(y):
    return MY + (y - oy_mm) * S


W = int(2 * MX + POLOLU_W * S)
H = int(2 * MY + POLOLU_L * S)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     f'font-family="Helvetica, Arial, sans-serif">',
     f'<rect width="{W}" height="{H}" fill="#ffffff"/>']


def text(x, y, s, size=13, c="#222", anchor="start", weight="normal", rotate=None):
    t = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate is not None else ""
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{c}" text-anchor="{anchor}" '
             f'font-weight="{weight}"{t}>{s}</text>')


text(W / 2, 34, "Pololu G2 24v13 driver (U2) on M5, seen from the top", 20, anchor="middle", weight="bold")
text(W / 2, 58, "As on populate-top.svg: M5's top edge up, From Core (J30) off to the left. "
     "Component side up.", 13, "#555", "middle")

# outline
o.append(f'<rect x="{sx(ox_mm):.1f}" y="{sy(oy_mm):.1f}" width="{POLOLU_W * S:.1f}" height="{POLOLU_L * S:.1f}" '
         f'rx="6" fill="#2f7f7a" fill-opacity="0.18" stroke="#2f7f7a" stroke-width="2"/>')
cx = sx(ox_mm) + POLOLU_W * S / 2
text(cx, sy(oy_mm) + 70, "power end", 14, "#2f7f7a", "middle", "bold")
text(cx, sy(oy_mm) + 88, "(big terminal holes)", 12, "#2f7f7a", "middle")
text(cx, sy(oy_mm) + POLOLU_L * S / 2, "Pololu G2", 16, "#2f7f7a", "middle", "bold")
text(cx, sy(oy_mm) + POLOLU_L * S - 70, "logic end", 14, "#2f7f7a", "middle", "bold")

top_y = sy(oy_mm)
bot_y = sy(oy_mm) + POLOLU_L * S
for name, x, y, _, _ in POLOLU_PINS:
    bx, by = board_xy(x, y)
    X, Y = sx(bx), sy(by)
    c = COLOUR[name]
    o.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="11" fill="{c}" stroke="#000" stroke-width="1"/>')
    o.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="4" fill="#fff"/>')
    net, where = WHERE[name]
    lab = LABEL.get(name, name)
    in_row = abs(y - y0p) < 0.1 or abs(y - POLOLU_PINS[-1][2]) < 0.1
    if not in_row:                                # VREF and the second logic ground hole: label to the left
        lx = sx(ox_mm) - 16
        o.append(f'<line x1="{X - 11:.1f}" y1="{Y:.1f}" x2="{lx + 6:.1f}" y2="{Y:.1f}" stroke="{c}" stroke-width="1.5"/>')
        text(lx, Y - 2, f'{lab}', 14, c, "end", "bold")
        text(lx, Y + 14, f'{net}: {where}', 11, "#333", "end")
        continue
    if by < oy_mm + POLOLU_L / 2:                 # power row: labels above, reading upwards
        o.append(f'<line x1="{X:.1f}" y1="{Y - 11:.1f}" x2="{X:.1f}" y2="{top_y - 10:.1f}" stroke="{c}" stroke-width="1.5"/>')
        text(X + 5, top_y - 16, f'<tspan font-weight="bold" fill="{c}">{lab}</tspan>  {net}', 13, "#222", rotate=-90)
    else:                                         # logic row: labels below, reading downwards
        o.append(f'<line x1="{X:.1f}" y1="{Y + 11:.1f}" x2="{X:.1f}" y2="{bot_y + 10:.1f}" stroke="{c}" stroke-width="1.5"/>')
        text(X - 5, bot_y + 16, f'<tspan font-weight="bold" fill="{c}">{lab}</tspan>  {net}', 13, "#222", rotate=90)

# where the power pins go, written once at the side (they are in pairs)
ry = sy(oy_mm) - 40
rx = sx(ox_mm) + POLOLU_W * S + 30
for i, (k, t) in enumerate([("VIN", "VM: From Core power (J32 pin 1, lower pole)"),
                            ("OUTA", "BRAKE_M+: To actuator motor (J33 pin 1)"),
                            ("OUTB", "BRAKE_M−: To actuator motor (J33 pin 2)"),
                            ("GND", "PGND: From Core power (J32 pin 2, upper pole)")]):
    text(rx, ry + 30 + 18 * i, f'<tspan font-weight="bold" fill="{COLOUR[k]}">{k} ×2</tspan>  {t}', 11)
for i, k in enumerate(["CS", "FLT", "SLP", "PWM", "DIR", "GNDL", "VM", "3V3"]):
    net, where = WHERE[k]
    text(rx, bot_y - 110 + 18 * i, f'<tspan font-weight="bold" fill="{COLOUR[k]}">{LABEL.get(k, k)}</tspan>  {where}', 11)

text(W / 2, H - 22, "Pin positions: Pololu md31a drill guide (tools/pololu_g2.py). Nets: docs/netlist.net. "
     "Made by tools/make_driver_pinout_svg.py.", 11, "#777", "middle")
o.append("</svg>")
out = os.path.join(HERE, "..", "docs", "driver-pinout.svg")
open(out, "w").write("\n".join(o) + "\n")
print("wrote", os.path.normpath(out))
