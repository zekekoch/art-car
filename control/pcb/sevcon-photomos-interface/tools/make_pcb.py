"""Build the single-sided board from the schematic netlist (run with /usr/bin/python3).

Copper is on B.Cu only. SMD parts sit on the bottom with the copper; the
through-hole connectors and indicator LEDs sit on top. Coordinates below are
in mm, top view, origin at the board's top-left corner.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from sexpr import parse, find, findall

PROJ = sys.argv[1]
NAME = "sevcon-photomos-interface"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
OX, OY = 50.0, 50.0                 # board placed away from the page corner
W, H = 80.0, 48.0

def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))

# ------------------------------------------------------------------ netlist
net = parse(open(PROJ + "/netlist.net").read())[0]
comps = {}
for c in findall(find(net, "components"), "comp"):
    ref = find(c, "ref")[1]
    fields = {}
    fl = find(c, "fields")
    if fl:
        for f in findall(fl, "field"):
            fields[find(f, "name")[1]] = f[2] if len(f) > 2 and not isinstance(f[2], list) else ""
    ts = find(c, "tstamps")
    comps[ref] = dict(value=find(c, "value")[1], footprint=find(c, "footprint")[1],
                      tstamp=ts[1], fields=fields)
pinnet = {}
for n in findall(find(net, "nets"), "net"):
    name = find(n, "name")[1]
    for node in findall(n, "node"):
        pinnet[(find(node, "ref")[1], find(node, "pin")[1])] = name

board = pcbnew.NewBoard(PROJ + "/%s.kicad_pcb" % NAME)
netitems = {}
def netitem(name):
    if name not in netitems:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netitems[name] = ni
    return netitems[name]

# ------------------------------------------------------------------ placement
# ref: (x, y, side, candidate rotation, {pad: expected (x, y)} used to pick the orientation)
yu = 24.0
LANES = {  # channel: (K lane y, +5V lane y)
    "FWD": (32.89, 37.97), "REV": (25.27, 30.35), "FS1": (17.65, 22.73), "SPARE": (10.03, 15.11)}
CH = ["FWD", "REV", "FS1", "SPARE"]
place = {
    "U1": (22.0, yu, "B", {"1": (19.525, 28.445), "8": (19.525, 19.555), "9": (24.475, 19.555), "16": (24.475, 28.445)}),
    "U2": (60.0, 31.62, "B", {"1": (56.55, 35.43), "4": (56.55, 27.81), "5": (63.45, 27.81), "8": (63.45, 35.43)}),
    "U3": (60.0, 16.38, "B", {"1": (56.55, 20.19), "4": (56.55, 12.57), "5": (63.45, 12.57), "8": (63.45, 20.19)}),
    "J1": (7.0, 31.5, "F", {"1": (7.0, 31.5), "6": (7.0, 16.5)}),
    "J2": (72.0, 34.5, "F", {"1": (72.0, 34.5), "8": (72.0, 13.5)}),
}
for i, ch in enumerate(CH):
    k, a = LANES[ch]
    rA, rI, d = "R%d" % (i + 1), "R%d" % (i + 5), "D%d" % (i + 1)
    place[rA] = (49.0, a, "B", {"/+5V": (47.5375, a)})            # +5V pad on the left
    place[rI] = (39.6, k + 2.54, "B", {"/+5V": (38.1375, k + 2.54)})
    place[d] = (44.0, k, "F", {"1": (44.0, k), "2": (44.0, k + 2.54)})
for i, (x, y) in enumerate([(4, 4), (76, 4), (4, 44), (76, 44)]):
    place["H%d" % (i + 1)] = (x, y, "F", {})

def pad_xy(pad):
    p = pad.GetPosition()
    return ToMM(p.x) - OX, ToMM(p.y) - OY

fps = {}
for ref, c in comps.items():
    lib, name = c["footprint"].split(":")
    path = PROJ + "/sevcon_interface.pretty" if lib == "sevcon_interface" else "%s/%s.pretty" % (FPDIR, lib)
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["tstamp"]))
    fp.SetSheetname("/")
    fp.SetSheetfile(NAME + ".kicad_sch")
    for k, v in c["fields"].items():
        if k in ("Footprint", "Value", "Reference"):
            continue
        fp.SetField(k, v)
        f = fp.GetField(k)
        if f:
            f.SetVisible(False)
            f.SetLayer(pcbnew.F_Fab)
    board.Add(fp)
    if ref.startswith("H"):
        fp.Reference().SetVisible(False)
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netitem(n))
    x, y, side, expect = place[ref]
    best = None
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(0)
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(P(0, 0))
        fp.SetOrientationDegrees(rot)
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        # anchor: for parts with a pin-1 origin, place pad 1 at (x, y); else the footprint origin
        fp.SetPosition(P(x, y))
        ok = True
        for key, (ex, ey) in expect.items():
            pads = [p for p in fp.Pads() if p.GetNumber() == key or p.GetNetname() == key]
            if not pads:
                ok = False; break
            px, py = pad_xy(pads[0])
            if abs(px - ex) > 0.01 or abs(py - ey) > 0.01:
                ok = False; break
        if ok:
            best = rot; break
    if best is None:
        raise SystemExit("no orientation fits %s" % ref)
    fps[ref] = fp

def padpos(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            return pad_xy(p)
    raise KeyError((ref, num))

def padnet(ref, netname):
    for p in fps[ref].Pads():
        if p.GetNetname() == netname:
            return pad_xy(p)
    raise KeyError((ref, netname))

# ------------------------------------------------------------------ tracks
def route(netname, pts, w=0.4):
    ni = netitem(netname)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2))
        t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(ni)
        board.Add(t)

def diag(x, y, ty):
    """45-degree run from (x, y) to height ty."""
    return (round(x + abs(ty - y), 4), ty)

N = {}
for ch in CH:
    N["IN_" + ch] = "/IN_" + ch
    N["K_" + ch] = "/K_" + ch
# nets that come from the netlist by pad (anode and indicator nets are auto-named)
def net_of(ref, num):
    return pinnet[(ref, num)]

# logic side: J1 -> ULN2003A inputs
j = {n: padpos("J1", str(n)) for n in range(1, 7)}
u = {n: padpos("U1", str(n)) for n in range(1, 17)}
xk = 12.0
route("/IN_FWD", [j[2], (xk, j[2][1]), diag(xk, j[2][1], u[1][1]), u[1]])
route("/IN_REV", [j[3], (xk, j[3][1]), diag(xk, j[3][1], u[3][1]), u[3]])
route("/IN_FS1", [j[4], (xk, j[4][1]), diag(xk, j[4][1], u[5][1]), u[5]])
route("/IN_SPARE", [j[5], (xk, j[5][1]), diag(xk, j[5][1], u[7][1]), u[7]])
# GND trunk under the chip joins unused inputs 2/4/6 to pin 8
gx = 21.4
route("GND", [(gx, u[8][1]), (gx, u[2][1])])
for n in (2, 4, 6, 8):
    route("GND", [(gx, u[n][1]), u[n]])
# +5V trunk under the chip joins COM (9) and unused outputs 15/13/11, exits at the bottom
vx = 22.6
rail_y = j[1][1]
route("/+5V", [(vx, u[9][1]), (vx, rail_y)])
for n in (9, 11, 13, 15):
    route("/+5V", [(vx, u[n][1]), u[n]])
# +5V enters at J1.6 above the chip; GND enters at J1.1 below it
route("/+5V", [j[6], (vx, j[6][1]), (vx, u[9][1])])
route("GND", [(gx, u[2][1]), (gx, j[1][1]), j[1]])
# fan-out from the ULN2003A outputs to the lanes
xs = 25.6
src = {"K_FWD": 16, "+5V_REV": 15, "K_REV": 14, "+5V_FS1": 13, "K_FS1": 12, "+5V_SPARE": 11, "K_SPARE": 10}
lane_start = {}
for key, pin in src.items():
    kind, ch = key.split("_")
    ty = LANES[ch][0] if kind == "K" else LANES[ch][1]
    end = diag(xs, u[pin][1], ty)
    netname = "/K_" + ch if kind == "K" else "/+5V"
    route(netname, [u[pin], (xs, u[pin][1]), end])
    lane_start[key] = end
# FWD +5V lane comes from the bottom rail
a_fwd = LANES["FWD"][1]
lane_start["+5V_FWD"] = diag(vx, rail_y, a_fwd)
route("/+5V", [(vx, rail_y), lane_start["+5V_FWD"]])

# middle: indicators, LED resistors, jogs into the PhotoMOS inputs
xj = 52.5
for i, ch in enumerate(CH):
    k, a = LANES[ch]
    rA, rI, d = "R%d" % (i + 1), "R%d" % (i + 5), "D%d" % (i + 1)
    um, an, kn = ("U2", "1", "2") if ch == "FWD" else ("U2", "3", "4") if ch == "REV" else \
                 ("U3", "1", "2") if ch == "FS1" else ("U3", "3", "4")
    # +5V lane: lane start -> indicator tap -> LED resistor
    tap = padnet(rI, "/+5V")
    ra5 = padnet(rA, "/+5V")
    route("/+5V", [lane_start["+5V_" + ch], (tap[0], a), ra5])
    route("/+5V", [tap, (tap[0], a)])
    # indicator: resistor -> LED anode
    ind_net = [p.GetNetname() for p in fps[rI].Pads() if p.GetNetname() != "/+5V"][0]
    route(ind_net, [padnet(rI, ind_net), padpos(d, "2")])
    # LED resistor -> PhotoMOS anode
    anet = [p.GetNetname() for p in fps[rA].Pads() if p.GetNetname() != "/+5V"][0]
    ap = padpos(um, an)
    rp = padnet(rA, anet)
    pts = [rp]
    if abs(ap[1] - rp[1]) > 1e-3:
        pts += [(xj, rp[1]), diag(xj, rp[1], ap[1])]
    route(anet, pts + [ap])
    # K lane: fan-out end -> LED cathode -> PhotoMOS cathode
    kp = padpos(um, kn)
    pts = [lane_start["K_" + ch], padpos(d, "1")]
    if abs(kp[1] - k) > 1e-3:
        pts += [(xj, k), diag(xj, k, kp[1])]
    route("/K_" + ch, pts + [kp])

# pack side: PhotoMOS outputs -> J2, one pair per channel
outs = [("U2", "8"), ("U2", "7"), ("U2", "6"), ("U2", "5"), ("U3", "8"), ("U3", "7"), ("U3", "6"), ("U3", "5")]
for idx, (um, pn) in enumerate(outs):
    s = padpos(um, pn)
    t = padpos("J2", str(idx + 1))
    nn = net_of(um, pn)
    route(nn, [s, (66.0, s[1]), diag(66.0, s[1], t[1]), t], w=0.5)

# ------------------------------------------------------------------ outline, keepout, text
def seg(layer, x1, y1, x2, y2, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2))
    s.SetLayer(layer); s.SetWidth(FromMM(w))
    board.Add(s)

for (x1, y1, x2, y2) in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
    seg(pcbnew.Edge_Cuts, x1, y1, x2, y2, 0.1)

# isolation strip under the PhotoMOS packages: no tracks, no pour (pads allowed)
z = pcbnew.ZONE(board)
z.SetIsRuleArea(True)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
z.SetLayerSet(ls)
z.SetZoneName("Isolation gap")
ol = z.Outline(); ol.NewOutline()
for (x, y) in [(58.0, 0.5), (62.0, 0.5), (62.0, H - 0.5), (58.0, H - 0.5)]:
    ol.Append(FromMM(OX + x), FromMM(OY + y))
board.Add(z)

def txt(s, x, y, layer, size=1.0, just=0, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
    t.SetHorizJustify(just)
    if angle:
        t.SetTextAngleDegrees(angle)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Fab):
        t.SetMirrored(True)
    board.Add(t)

L, R = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT
C = pcbnew.GR_TEXT_H_ALIGN_CENTER
for n, lab in zip(range(1, 7), ["GND", "FWD", "REV", "FS1", "SPR", "+5V"]):
    txt(lab, 11.5, j[n][1], pcbnew.F_SilkS, 1.0, L)
for n, lab in zip(range(1, 9), ["FWD A", "FWD B", "REV A", "REV B", "FS1 A", "FS1 B", "SPR A", "SPR B"]):
    txt(lab, 68.4, padpos("J2", str(n))[1], pcbnew.F_SilkS, 0.9, R)
for i, lab in enumerate(["FWD", "REV", "FS1", "SPR"]):
    k = LANES[CH[i]][0]
    txt(lab, 47.0, k + 1.27, pcbnew.F_SilkS, 1.0, L)
    r = fps["D%d" % (i + 1)].Reference()       # LED reference on the other side of the LED
    r.SetPosition(P(41.4, k + 1.27)); r.SetHorizJustify(R); r.SetTextAngleDegrees(0)
txt("LOGIC", 30.0, 2.2, pcbnew.F_SilkS, 1.2, C)
txt("SEVCON (isolated)", 67.0, 2.2, pcbnew.F_SilkS, 1.0, C)
txt("Sevcon input interface rev A  2026-10-29", 40.0, 45.8, pcbnew.F_SilkS, 1.0, C)
for y in range(4, int(H) - 3, 3):
    seg(pcbnew.F_SilkS, 60.0, y, 60.0, y + 1.5, 0.15)
txt("BOTTOM (copper side)", 40.0, 45.8, pcbnew.B_SilkS, 1.0, C)

# ------------------------------------------------------------------ save
pcbnew.SaveBoard(PROJ + "/%s.kicad_pcb" % NAME, board)
print("footprints:", len(fps), "tracks:", len(board.GetTracks()), "nets:", len(netitems))
