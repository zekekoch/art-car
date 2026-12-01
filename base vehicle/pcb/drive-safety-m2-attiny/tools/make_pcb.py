"""Place and route the M2 Safety (ATtiny84) board from the schematic netlist. Run with KiCad's Python (see build.sh).

Copper is on B.Cu only. Every part is through-hole and goes in from the plain side.
Tracks on F.Cu are not copper: each one is a wire link soldered between its two end holes.
Coordinates are mm, top view, origin at the board's top-left corner.
"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from sexpr import parse, find, findall

PROJ = sys.argv[1]
NAME = "drive-safety-m2-attiny"
LIB = "drive_safety"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
OX, OY = 40.0, 40.0
W, H = 92.0, 80.0

def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))

# ------------------------------------------------------------------ netlist
net = parse(open(PROJ + "/docs/netlist.net").read())[0]
comps = {}
for c in findall(find(net, "components"), "comp"):
    ref = find(c, "ref")[1]
    fields = {}
    fl = find(c, "fields")
    if fl:
        for f in findall(fl, "field"):
            fields[find(f, "name")[1]] = f[2] if len(f) > 2 and not isinstance(f[2], list) else ""
    comps[ref] = dict(value=find(c, "value")[1], footprint=find(c, "footprint")[1],
                      tstamp=find(c, "tstamps")[1], fields=fields)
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
# through-hole: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "placement.py")).read())
SMD = {}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 4.0, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 4.0, H - 4.0)}

def pad_xy(pad):
    p = pad.GetPosition()
    return ToMM(p.x) - OX, ToMM(p.y) - OY

def padof(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return p

DIRS = {"R": (1, 0), "L": (-1, 0), "U": (0, -1), "D": (0, 1)}
fps = {}
for ref, c in comps.items():
    lib, name = c["footprint"].split(":")
    path = PROJ + "/%s.pretty" % LIB if lib == LIB else "%s/%s.pretty" % (FPDIR, lib)
    fp = IO.FootprintLoad(path, name)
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
    board.Add(fp)
    fp.Reference().SetLayer(pcbnew.F_Fab)         # no silkscreen on a milled board
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netitem(n))
    def setup(rot, bottom):
        fp.SetOrientationDegrees(0)
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(P(0, 0))
        fp.SetOrientationDegrees(rot)
        if bottom:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    ok = False
    if ref in THT:
        x, y, d = THT[ref]
        for rot in (0, 90, 180, 270):
            setup(rot, False)
            a, b = pad_xy(padof(fp, "1")), pad_xy(padof(fp, "2"))
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if abs((b[0] - a[0]) / L - DIRS[d][0]) < 0.01 and abs((b[1] - a[1]) / L - DIRS[d][1]) < 0.01:
                o = fp.GetPosition()
                fp.SetPosition(VECTOR2I(o.x + FromMM(x - a[0]), o.y + FromMM(y - a[1])))
                ok = True
                break
    elif ref in SMD:
        x, y, hv, first = SMD[ref]
        for rot in ((0, 180) if hv == "H" else (90, 270)):
            setup(rot, True)
            fp.SetPosition(P(x, y))
            pf = [p for p in fp.Pads() if p.GetNetname() == first][0]
            po = [p for p in fp.Pads() if p.GetNetname() != first][0]
            k = 0 if hv == "H" else 1
            if pad_xy(pf)[k] < pad_xy(po)[k]:
                ok = True
                break
    elif ref in HOLES:
        setup(0, False)
        fp.SetPosition(P(*HOLES[ref]))
        fp.Reference().SetVisible(False)
        ok = True
    if not ok:
        raise SystemExit("could not place %s" % ref)
    fps[ref] = fp


# ------------------------------------------------------------------ hand routing
# tools/routes.txt, one item per line ("#" starts a comment):
#   NET [WIDTH]: P P P ...        a copper track (B.Cu) through the points
#   link NET: P P [P ...]         a wire link: a 0.9 mm hole at each end, the wire drawn on F.Cu. Two points
#                                 are a straight jumper; more are a hand-cut wire bent through them
# A point is x,y in mm (top view, from the board's top-left corner) or REF.PIN for that pad's centre.
# NET may be written without its leading "/". WIDTH defaults to 0.8 for GND and +5V and 0.4 for everything else.
WIRE, VIA_D, VIA_DRILL, VIA2_D, VIA2_DRILL = 0.6, 2.0, 0.9, 2.3, 1.3
NETW = {"GND": 0.8, "/+5V": 0.8}
padcell = {}
for ref, fp in fps.items():
    for pad in fp.Pads():
        padcell.setdefault((ref, pad.GetNumber()), pad_xy(pad))
netnames = set(pinnet.values())
def netname(n):
    if n in netnames:
        return n
    if "/" + n in netnames:
        return "/" + n
    raise SystemExit("routes.txt: unknown net %s" % n)
def point(t):
    if "," in t:
        x, y = t.split(",")
        return (float(x), float(y))
    ref, pin = t.split(".")
    return padcell[(ref, pin)]
tracks, vias = [], []
LINKS = []
for ln, l in enumerate(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "routes.txt")), 1):
    l = l.split("#")[0].strip()
    if not l:
        continue
    head_, _, body = l.partition(":")
    words = head_.split()
    pts = [point(t) for t in body.split()]
    if words[0] == "link":
        name = netname(words[1])
        assert len(pts) >= 2, ln
        for p, q in zip(pts, pts[1:]):
            tracks.append((name, p, q, WIRE, 1))
        vias.extend([(name, pts[0]), (name, pts[-1])])
        LINKS.append((name, pts[0], pts[-1], sum(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(pts, pts[1:])), len(pts) > 2))
        continue
    name = netname(words[0])
    w = float(words[1]) if len(words) > 1 else NETW.get(name, 0.4)
    # a track from a pad to a pin on another net is an error the DRC will catch; nothing to check here
    for p, q in zip(pts, pts[1:]):
        tracks.append((name, p, q, w, 0))
vias = sorted(set(vias))
# every connected pin needs a track that ends on its centre: a track that only brushes the edge of a pad passes
# DRC but is a weak joint on a milled board and looks unconnected in KiCad
ends = {}
for name, p, q, w, layer in tracks:
    if not layer:
        ends.setdefault(name, []).extend([p, q])
loose = sorted("%s.%s (%s)" % (ref, pin, pinnet[(ref, pin)]) for (ref, pin), c in padcell.items()
               if (ref, pin) in pinnet and not pinnet[(ref, pin)].startswith("unconnected-") and ref not in HOLES
               and not any(math.hypot(e[0] - c[0], e[1] - c[1]) < 0.05 for e in ends.get(pinnet[(ref, pin)], [])))
if loose:
    raise SystemExit("routes.txt: no track ends on the centre of: " + ", ".join(loose))
print("hand-routed: %d track segments, %d wire links" % (sum(1 for t in tracks if not t[4]), len(LINKS)))
for name, a, b, L, bent in LINKS:
    p = L / 2.54
    kind = "hand-cut wire, bent" if bent else ("%d-pitch jumper" % round(p) if abs(p - round(p)) < 0.04 and round(p) in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50) else "hand-cut wire, straight")
    print("  link %-12s %5.1f,%5.1f to %5.1f,%5.1f  %5.1f mm  %s" % (name, a[0], a[1], b[0], b[1], L, kind))
# pad table for writing routes.txt
with open(os.environ.get("PADS_OUT", "/dev/null"), "w") as f:
    for (ref, pin), (x, y) in sorted(padcell.items()):
        f.write("%-4s %-3s %-14s %7.2f %7.2f\n" % (ref, pin, pinnet.get((ref, pin), "-"), x, y))

# ------------------------------------------------------------------ write tracks
for name, a, b, w, layer in tracks:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P(*a)); t.SetEnd(P(*b))
    t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.F_Cu if layer else pcbnew.B_Cu); t.SetNet(netitem(name))
    board.Add(t)
shared = 0
for name, xy in vias:
    ends = sum(1 for t in tracks if t[4] and t[0] == name for q in (t[1], t[2]) if math.hypot(q[0] - xy[0], q[1] - xy[1]) < 1e-3)
    d, drill = (VIA2_D, VIA2_DRILL) if ends > 1 else (VIA_D, VIA_DRILL)
    shared += ends > 1
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(*xy))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    try:
        v.SetWidth(pcbnew.F_Cu, FromMM(d))
    except TypeError:
        v.SetWidth(FromMM(d))
    v.SetDrill(FromMM(drill))
    v.SetNet(netitem(name))
    board.Add(v)

# ------------------------------------------------------------------ outline and text
def seg(layer, x1, y1, x2, y2, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2))
    s.SetLayer(layer); s.SetWidth(FromMM(w))
    board.Add(s)
for a in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
    seg(pcbnew.Edge_Cuts, *a)

def txt(s, x, y, layer, size=1.0, just=pcbnew.GR_TEXT_H_ALIGN_CENTER, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
    t.SetHorizJustify(just)
    if angle:
        t.SetTextAngleDegrees(angle)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Fab):
        t.SetMirrored(True)
    board.Add(t)
SHORT = {"/+5V": "5V", "/+5V_SAFE": "5VS", "/SAFE_OK": "SAFE", "/HEARTBEAT": "HB", "/NEUTRAL": "NEUT",
         "/LOOP_A": "A", "/LOOP_B": "B", "/LOOP_C": "C", "/APPLY": "APPLY"}
for ref in [r for r in THT if r.startswith("J") and r != "J43"]:
    x, y, d = THT[ref]
    for pad in fps[ref].Pads():
        px, py = pad_xy(pad)
        if (px, py) != padcell[(ref, pad.GetNumber())]:
            continue
        lab = SHORT.get(pad.GetNetname(), pad.GetNetname().lstrip("/"))
        # label just inside the rear pin, on the side away from the wire entry
        if d == "L":   txt(lab, px, py + 3.2, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_LEFT, 90)
        elif d == "U": txt(lab, px - 3.0, py, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        elif d == "D": txt(lab, px + 3.0, py, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_LEFT)
        else:          txt(lab, px, py - 3.2, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_LEFT, 90)
txt("M2 Safety ATtiny rev A", W / 2, H - 1.6, pcbnew.F_SilkS, 1.0)
txt("COPPER SIDE", W / 2, H - 1.6, pcbnew.B_SilkS, 1.0)

pcbnew.SaveBoard(PROJ + "/%s.kicad_pcb" % NAME, board)
print("footprints:", len(fps), "track segments:", len(tracks), "link holes:", len(vias), "of which shared by two links:", shared)
