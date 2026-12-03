#!/usr/bin/env python3
"""Draw the four-view dimension sketch of the base vehicle (views.svg).

    python3 make_views.py

Reads measurements.json next to this file. No dependencies. All views are to
one scale, in inches, and show the vehicle the way the 1:12 model builds it:
level, no tower, every bay a rectangular opening 13 in deep.
Solid black = measured; dashed grey = estimate; dotted = bay below the deck.

Orientation matches make_sheet.py: FRONT on the left of the top and side
views, so the vehicle's LEFT side is at the bottom of the top view.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
M = json.loads((HERE / "measurements.json").read_text())

F = M["frame"]
L, W_F, W_M, W_R, TUBE = F["length"], F["width_front"], F["width_mid"], F["width_rear"], F["rail_tube"]
FA = M["axles"]["model"]["front_axle_x"]
RA = M["axles"]["model"]["rear_axle_x"]
H = M["heights"]
DECK, CLEAR = H["model_deck_top"], H["min_clearance"]
BAYS = M["bays"]
DEPTH = max(b["depth"] for b in BAYS)
BOT = DECK - DEPTH - M["model_assumptions"]["pocket_floor"]
WELLS = M["wheel_wells"]
TIRE_D, TIRE_W = M["wheels"]["diameter"], M["wheels"]["width"]

INK, EST, SOFT = "#111", "#777", "#aaa"
FS = 2.7                                   # base font size, in drawing inches
out = []


def fmt(v):
    """Inches with quarter fractions where they are exact."""
    whole, frac = int(v), round(v - int(v), 3)
    sym = {0.0: "", 0.25: "¼", 0.5: "½", 0.75: "¾"}.get(frac)
    if sym is None:
        return f"{v:g}"
    return f"{whole if whole or not sym else ''}{sym}"


def line(x1, y1, x2, y2, c=INK, w=.45, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"{d}/>')


def rect(x, y, w, h, c=INK, sw=.45, dash=None, fill="none", rx=0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" stroke="{c}" stroke-width="{sw}"{d}/>')


def text(x, y, s, size=FS, anchor="middle", c=INK, weight="400", rot=None):
    r = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot is not None else ""
    out.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{c}"{r}>{s}</text>')


def hdim(x1, x2, y, s, est=False, above=True):
    c = EST if est else INK
    line(x1, y, x2, y, c, .3, "1.2 .8" if est else None)
    for x in (x1, x2):
        line(x, y - 1.3, x, y + 1.3, c, .3)
    text((x1 + x2) / 2, y - 1.1 if above else y + 3.2, s, c=c)


def vdim(x, y1, y2, s, est=False, side="left"):
    c = EST if est else INK
    line(x, y1, x, y2, c, .3, "1.2 .8" if est else None)
    for y in (y1, y2):
        line(x - 1.3, y, x + 1.3, y, c, .3)
    if side == "left":
        text(x - 1.2, (y1 + y2) / 2 + 1, s, anchor="end", c=c)
    else:
        text(x + 1.2, (y1 + y2) / 2 + 1, s, anchor="start", c=c)


def ext(x1, y1, x2, y2):
    line(x1, y1, x2, y2, SOFT, .2)


def title(x, y, s, sub=""):
    text(x, y, s, 3.6, "start", INK, "700")
    if sub:
        text(x, y + 3.8, sub, 2.4, "start", EST)




def wid(x):
    return W_F + (W_R - W_F) * x / L


def tire_centre(ax):
    return wid(ax) / 2 - TUBE - WELLS["front"]["width"] / 2


# =============================================================== TOP VIEW ===
OX, TOPY = 24.0, 40.0
CY = TOPY + W_F / 2                        # centreline on the page


def poly(pts, c=INK, sw=.7, fill="none"):
    p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    out.append(f'<polygon points="{p}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>')


title(OX - 14, 16, "TOP", "front on the left; vehicle's left side at the bottom")
text(OX - 3, TOPY - 7, "FRONT", 3, "end", INK, "700")
text(OX + L + 3, TOPY - 7, "REAR", 3, "start", INK, "700")
poly([(OX, CY - W_F / 2), (OX + L, CY - W_R / 2), (OX + L, CY + W_R / 2), (OX, CY + W_F / 2)])
poly([(OX + TUBE, CY - W_F / 2 + TUBE), (OX + L - TUBE, CY - W_R / 2 + TUBE),
      (OX + L - TUBE, CY + W_R / 2 - TUBE), (OX + TUBE, CY + W_F / 2 - TUBE)], INK, .25)
line(OX - 4, CY, OX + L + 4, CY, SOFT, .2, "5 1.2 1 1.2")
text(OX + L, TOPY - 2, f"perimeter: {fmt(TUBE)} tube steel   diagonals {fmt(F['diagonal_lf_rr'])} / {fmt(F['diagonal_rf_lr'])}", 2.4, "end")

for end, ax in (("front", FA), ("rear", RA)):
    wl, ww = WELLS[end]["length"], WELLS[end]["width"]
    line(OX + ax, TOPY - 3, OX + ax, TOPY + W_F + 11, INK, .25, "4 1 1 1")
    for s in (-1, 1):
        rin = wid(ax) / 2 - TUBE
        y0 = CY + s * rin if s < 0 else CY + rin - ww
        rect(OX + ax - wl / 2, y0, wl, ww, INK, .45, fill="#fff")
        tc = tire_centre(ax)
        rect(OX + ax - TIRE_D / 2, CY + s * tc - TIRE_W / 2, TIRE_D, TIRE_W, EST, .35, "1.6 1", rx=1)
    text(OX + ax, CY - wid(ax) / 2 + TUBE + ww + 3.2, f"wheel well {fmt(wl)} × {fmt(ww)}", 2.3)

LABEL = {"front": "front bay", "battery": "battery bay", "electronics": "electronics", "motor": "motor", "back": "back bay"}
for b in BAYS:
    x0, bl, bw = b["x0"], b["length"], b["width"]
    rect(OX + x0, CY - bw / 2, bl, bw, INK, .3, ".8 .8")
    cx = OX + x0 + bl / 2
    sz = f"{fmt(bl)} × {fmt(bw)}"
    if bl < 10:
        text(cx + 1, CY, f"{LABEL[b['name']]} {sz}", 2.4, rot=-90)
    elif b["name"] == "motor":
        text(cx, CY - .6, "motor", 2.4)
        text(cx, CY + 2.6, sz, 2.4)
    else:
        text(cx, CY + 8, LABEL[b["name"]], 2.5)
        text(cx, CY + 11.3, sz, 2.5)

y1, y2 = TOPY + W_F + 9, TOPY + W_F + 17
for x in (0, L):
    ext(OX + x, TOPY + W_F + 1, OX + x, y2 + 2)
hdim(OX, OX + FA, y1, fmt(FA))
hdim(OX + FA, OX + RA, y1, f"{fmt(RA - FA)} wheelbase")
hdim(OX + RA, OX + L, y1, fmt(L - RA))
hdim(OX, OX + L, y2, f"{fmt(L)}  frame length", above=False)
text(OX + L + 2, y1 + 1, "axles by eye", 2.3, "start", EST)
vdim(OX - 8, CY - W_F / 2, CY + W_F / 2, fmt(W_F))
vdim(OX + L + 8, CY - W_R / 2, CY + W_R / 2, fmt(W_R), side="right")

# ============================================================== SIDE VIEW ===
GY = 172.0


def sy(h):
    return GY - h


title(OX - 14, 118, "LEFT SIDE", "drawn level, as the model is built")
text(OX - 3, sy(DECK) - 12, "FRONT", 3, "end", INK, "700")
text(OX + L + 3, sy(DECK) - 12, "REAR", 3, "start", INK, "700")
line(OX - 16, GY, OX + L + 16, GY, INK, .6)
rect(OX, sy(DECK), L, DECK - BOT, INK, .7, fill="#fff")
line(OX, sy(DECK - TUBE), OX + L, sy(DECK - TUBE), INK, .25)
for b in BAYS:
    if b["name"] == "motor":
        continue
    rect(OX + b["x0"], sy(DECK), b["length"], b["depth"], INK, .3, ".8 .8")
for end, ax in (("front", FA), ("rear", RA)):
    wl = WELLS[end]["length"]
    rect(OX + ax - wl / 2, sy(DECK - TUBE), wl, DECK - TUBE - BOT + .4, INK, .45, fill="#fff")
    line(OX + ax - wl / 2 + .3, sy(BOT) + .2, OX + ax + wl / 2 - .3, sy(BOT) + .2, "#fff", .9)
    out.append(f'<circle cx="{OX + ax:.2f}" cy="{sy(TIRE_D / 2):.2f}" r="{TIRE_D / 2}" fill="#fff" stroke="{INK}" stroke-width=".45"/>')
    out.append(f'<circle cx="{OX + ax:.2f}" cy="{sy(TIRE_D / 2):.2f}" r="2.6" fill="none" stroke="{INK}" stroke-width=".3"/>')
    line(OX + ax, sy(TIRE_D + 1), OX + ax, GY + 9, INK, .25, "4 1 1 1")
    hdim(OX + ax - wl / 2, OX + ax + wl / 2, sy(DECK) - 4, f"well {fmt(wl)}")
text(OX + (FA + RA) / 2, sy(2.2), f"wheels about Ø{fmt(TIRE_D)}", 2.4)
text(OX + 52.5, sy(DECK - 8), f"all bays {fmt(DEPTH)} deep", 2.4)
vdim(OX - 6, sy(DECK), sy(DECK - DEPTH), fmt(DEPTH))
ext(OX + L, sy(DECK), OX + L + 11, sy(DECK))
vdim(OX + L + 9, sy(DECK), GY, fmt(DECK), side="right")
text(OX + L + 2, sy(DECK) - 2, "deck top", 2.3, "start")
vdim(OX + L + 3, sy(BOT), GY, fmt(BOT), side="right")
y1, y2 = GY + 7, GY + 15
for x in (0, L):
    ext(OX + x, sy(BOT) + 1, OX + x, y2 + 2)
hdim(OX, OX + FA, y1, fmt(FA))
hdim(OX + FA, OX + RA, y1, fmt(RA - FA))
hdim(OX + RA, OX + L, y1, fmt(L - RA))
hdim(OX, OX + L, y2, fmt(L), above=False)

# ===================================================== FRONT AND REAR VIEWS ===
GY2 = 252.0


def ey(h):
    return GY2 - h


def end_view(cx, width, ax, name, sub, left_on_right):
    hw = width / 2
    title(cx - hw - 12, GY2 - 44, name, sub)
    line(cx - hw - 12, GY2, cx + hw + 12, GY2, INK, .6)
    tc = tire_centre(ax)
    for s in (-1, 1):
        rect(cx + s * tc - TIRE_W / 2, ey(TIRE_D), TIRE_W, TIRE_D, INK, .45, fill="#fff", rx=1.2)
    line(cx - tc, ey(TIRE_D / 2), cx + tc, ey(TIRE_D / 2), INK, .3)
    rect(cx - hw, ey(DECK), width, DECK - BOT, INK, .7, fill="#fff")
    line(cx - hw, ey(DECK - TUBE), cx + hw, ey(DECK - TUBE), INK, .25)
    span = 2 * tc + TIRE_W
    hdim(cx - span / 2, cx + span / 2, GY2 + 7, f"{fmt(round(span * 4) / 4)} over tires, est.", est=True)
    for x in (cx - hw, cx + hw):
        ext(x, ey(BOT) + 1, x, GY2 + 17)
    hdim(cx - hw, cx + hw, GY2 + 15, f"{fmt(width)} frame", above=False)
    lr = ("R", "L") if left_on_right else ("L", "R")
    text(cx - hw - 10, ey(DECK) - 5, lr[0], 3, c=EST, weight="700")
    text(cx + hw + 10, ey(DECK) - 5, lr[1], 3, c=EST, weight="700")
    return hw


fb = next(b for b in BAYS if b["name"] == "front")
kb = next(b for b in BAYS if b["name"] == "back")
CXF, CXR = 50.0, 132.0
hw = end_view(CXF, W_F, FA, "FRONT", "looking at the front", True)
rect(CXF - fb["width"] / 2, ey(DECK), fb["width"], fb["depth"], INK, .3, ".8 .8")
text(CXF, ey(DECK - 6), f"front bay {fmt(fb['width'])} wide", 2.3)
vdim(CXF - hw - 5, ey(H["deck_top_front_right"]), GY2, fmt(H["deck_top_front_right"]))
vdim(CXF + hw + 5, ey(H["deck_top_front_left"]), GY2, fmt(H["deck_top_front_left"]), side="right")
hw = end_view(CXR, W_R, RA, "REAR", "looking at the rear", False)
rect(CXR - kb["width"] / 2, ey(DECK), kb["width"], kb["depth"], INK, .3, ".8 .8")
text(CXR, ey(DECK - 6), f"back bay {fmt(kb['width'])} wide", 2.3)
vdim(CXR + hw + 5, ey(DECK), GY2, fmt(DECK), side="right")

# ================================================================== NOTES ===
NY = GY2 + 30
line(10, NY - 6, 170, NY - 6, SOFT, .2)
line(12, NY - 1, 22, NY - 1, INK, .6)
text(24, NY, "measured 2 Dec 2026", 2.5, "start")
line(62, NY - 1, 72, NY - 1, EST, .4, "1.6 1")
text(74, NY, "estimate", 2.5, "start", EST)
line(96, NY - 1, 106, NY - 1, INK, .3, ".8 .8")
text(108, NY, "bay, below the deck", 2.5, "start")
am = M["axles"]["as_measured"]
notes = [
    "All dimensions in inches. One scale for all four views. This is the geometry the 1:12 printed model uses.",
    f"Axles were placed by eye: measured {fmt(am['front_face_to_front_axle'])} + {fmt(am['wheelbase'])} + "
    f"{fmt(am['rear_axle_to_rear_face'])} = 116½, so the missing 2½ is split between the two overhangs.",
    f"Drawn level. Model underside is {fmt(BOT)} off the floor ({fmt(DEPTH)} bays plus a floor). On the car the frame underside is "
    f"{fmt(H['underside_front'])} front, {fmt(H['underside_rear'])} rear, lowest point {fmt(CLEAR)}.",
    "Bay and wheel-well sizes are measured. Their positions along the frame are placed for the model: wells centred on the axles, bays packed between them.",
    f"Tire width ({fmt(TIRE_W)}) and where the tire sits in its well are estimates. Tower removed. Rear deck-top reading of {fmt(H['deck_top_rear'])} still open.",
]
for i, s in enumerate(notes):
    text(12, NY + 6 + i * 4, s, 2.4, "start")

VB_W, VB_H = 180, NY + 6 + len(notes) * 4 + 2
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VB_W} {VB_H:.0f}" width="{VB_W * 5}" height="{VB_H * 5:.0f}" '
       f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#fff"/>\n'
       f'<text x="10" y="8" font-size="4.4" font-weight="700" fill="{INK}">Base vehicle: four views with measurements</text>\n'
       + "\n".join(out) + "\n</svg>\n")
(HERE / "views.svg").write_text(svg)
print("wrote views.svg")
