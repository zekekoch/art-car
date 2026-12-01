"""Bottom-side test-point diagram for finding a 3.3 V to GND short.
usage: python make_shortfind.py <pcb> <out.svg>"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
OX = OY = 40.0; W, H = 110.0, 92.0; S = 9.0; M = 20; LEG = 330
mm = pcbnew.ToMM
def X(x): return M + (W - (mm(x) - OX)) * S          # mirrored: seen from the copper side
def Y(y): return M + (mm(y) - OY) * S
def XY(x, y): return M + (W - x) * S, M + y * S       # from board mm
COL = {"/+3V3": "#d62728", "/+3V3_B": "#ff7f0e", "GND": "#1f77b4", "/TEENSY_VIN": "#2ca02c"}
o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="Helvetica,Arial,sans-serif">' % (W*S+2*M, H*S+2*M+LEG),
     '<rect width="100%%" height="100%%" fill="white"/>',
     '<rect x="%d" y="%d" width="%g" height="%g" fill="#fbf6ee" stroke="#555" stroke-width="1.5"/>' % (M, M, W*S, H*S)]
def tracks(hl):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK": continue
        n = t.GetNetname(); c = COL.get(n)
        if bool(c) != hl: continue
        top = t.GetLayer() == pcbnew.F_Cu
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f" stroke-linecap="round"%s opacity="%s"/>' % (
            X(t.GetStart().x), Y(t.GetStart().y), X(t.GetEnd().x), Y(t.GetEnd().y), c or "#cfcfcf",
            max(mm(t.GetWidth()) * S, 2.2), ' stroke-dasharray="7 5"' if top else "", 0.9 if c else 1))
def pads(hl):
    for f in b.GetFootprints():
        for p in f.Pads():
            n = p.GetNetname(); c = COL.get(n)
            if bool(c) != hl: continue
            bb = p.GetBoundingBox(); w, h = mm(bb.GetWidth()) * S, mm(bb.GetHeight()) * S
            cx, cy = X(p.GetPosition().x), Y(p.GetPosition().y)
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (cx, cy, w/2, c or "#bdbdbd"))
            else:
                o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="%s"/>' % (cx-w/2, cy-h/2, w, h, c or "#bdbdbd"))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA" and bool(COL.get(t.GetNetname())) == hl:
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (X(t.GetPosition().x), Y(t.GetPosition().y), mm(t.GetWidth(pcbnew.B_Cu))*S/2, COL.get(t.GetNetname(), "#bdbdbd")))
tracks(False); pads(False); tracks(True); pads(True)
def P(ref, num):
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    return mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
def tag(lbl, at, off, fill="#111"):
    x, y = XY(*at); tx, ty = x + off[0], y + off[1]
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111" stroke-width="1.6"/>' % (x, y, tx, ty))
    o.append('<circle cx="%.1f" cy="%.1f" r="5" fill="none" stroke="#111" stroke-width="2"/>' % (x, y))
    o.append('<circle cx="%.1f" cy="%.1f" r="15" fill="%s"/><text x="%.1f" y="%.1f" font-size="17" font-weight="bold" fill="white" text-anchor="middle">%s</text>' % (tx, ty, fill, tx, ty + 6, lbl))
def mid(a, b2): return ((a[0]+b2[0])/2, (a[1]+b2[1])/2)
BLK, RED, ORG = "#111", "#b01414", "#c85f00"
tag("G", P("U1", "47"), (95, 45), "#1f77b4")
tag("A", P("U1", "46"), (-10, 95), RED)
tag("B", P("U1", "15"), (0, 60), ORG)
tag("1", mid(P("U1", "46"), P("U1", "47")), (-95, 30))
tag("2", mid(P("C8", "1"), P("C8", "2")), (115, -150))
tag("3", mid(P("U4", "2"), P("U4", "3")), (-40, -75))
tag("4", mid(P("R9", "1"), P("R10", "1")), (20, -80))
tag("5", P("J11", "7"), (0, 55))
tag("6", mid(P("J12", "7"), P("J12", "8")), (0, 55))
for name, at, dy in (("Teensy USB end", (9.5, 66), 0), ("J1 (power in)", (38, 3), 0), ("J11", (24, 74.5), 0), ("J12", (52, 74.5), 0), ("J13", (104, 62), 0), ("VIN row", (60, 37.2), 0), ("pin-0 row", (60, 58.6), 0)):
    x, y = XY(*at); o.append('<text x="%.1f" y="%.1f" font-size="15" fill="#555" text-anchor="middle">%s</text>' % (x, y, name))
ly = M + H*S + 34
def line(t, dy, bold=False, col="#111"):
    global ly
    o.append('<text x="%d" y="%d" font-size="17" fill="%s"%s>%s</text>' % (M, ly, col, ' font-weight="bold"' if bold else "", t)); ly += dy
line("M1 Core, copper side as you hold it (mirrored from the top view). Teensy removed, board unpowered.", 30, True)
for c, t in (("#d62728", "+3V3 copper (dashed = wire link on the other side)"), ("#ff7f0e", "+3V3_B copper"), ("#1f77b4", "GND copper"), ("#2ca02c", "Teensy VIN")):
    o.append('<rect x="%d" y="%d" width="26" height="12" fill="%s"/>' % (M, ly - 12, c)); o.append('<text x="%d" y="%d" font-size="16">%s</text>' % (M + 36, ly, t)); ly += 23
ly += 12
line("Step 1.  Black probe on G. Red probe on A, then on B. One of them reads near 0 ohms.", 26, True)
line("Step 2a.  If A is the short (red copper): inspect and scrape the grooves at 1, 2, 3, 4, 5 in that order.", 24)
line("1 = between the GND and 3.3 V socket joints.   2 = under and around C8.   3 = U4 bare pads 2 and 3.", 22, col="#444")
line("4 = R9 / R10 pads and the link joint beside them.   5 = J11 pin 7 against its neighbours.", 26, col="#444")
line("Step 2b.  If B is the short (orange copper): look at 6, the J12 joints for GND (pin 7) and +3V3 (pin 8).", 26)
line("Anywhere red or orange copper runs beside blue copper, a sliver across the milled groove will also do it.", 22, col="#444")
o.append("</svg>")
open(sys.argv[2], "w").write("\n".join(o))
