"""Place and route the Outputs board from the schematic netlist. Run with KiCad's Python (see build.sh).
The generator and router are the Logic board's (drive-logic-revA/tools), with the isolation gap and To Logic's (J2)
hand-laid tracks added.
The pcbnew calls that differ between KiCad 7 and KiCad 10 go through tools/kicad_compat.py.

Copper is on B.Cu only. SMD parts sit on the copper side; through-hole parts go in from the plain side.
Tracks on F.Cu are not copper: each one is a wire link soldered between its two end holes.
Coordinates are mm, top view (the plain side), origin at the board's top-left corner.

Where the connectors sit is in tools/placement.py.
The finished link holes are checked against LINK_TRACK_GAP and LINK_SMD_GAP below, and the build fails if
one is too close (M1 rev A's Next rev, after a link pad's solder bridged to SDA on 3 December 2026).
"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from sexpr import parse, find, findall

PROJ = sys.argv[1]
NAME = "drive-outputs-revA"
LIB = "outputs"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
import kicad_compat as KC
IO = KC.IO
OX, OY = 40.0, 40.0
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "placement.py")).read())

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
def pad_xy(pad):
    p = pad.GetPosition()
    return ToMM(p.x) - OX, ToMM(p.y) - OY

def pads_of(fp):
    """The footprint's pads in an order of our own: KiCad 7 and KiCad 10 list them differently. Of pads that share a
    number (three each for the Pololu driver's VIN, OUTA, OUTB, GND and GNDL) the middle one comes first: tracks start
    there, and tools/routes.txt was laid from there."""
    at = {}
    for p in fp.Pads():
        at.setdefault(p.GetNumber(), []).append(p.GetPosition())
    def key(p):
        q, g = p.GetPosition(), at[p.GetNumber()]
        mx, my = sum(v.x for v in g) / len(g), sum(v.y for v in g) / len(g)
        return p.GetNumber(), round(math.hypot(q.x - mx, q.y - my), -4), q.x, q.y
    return sorted(fp.Pads(), key=key)

def padof(fp, num):
    """The pad of that number. The WAGO blocks have three pads to a number; take the one nearest the footprint's
    anchor, so the placement does not depend on the order a KiCad version lists pads in (KiCad 10 put both WAGO
    blocks 5 mm from where KiCad 7 did, 15 December 2026)."""
    o = fp.GetPosition()
    c = [p for p in pads_of(fp) if p.GetNumber() == num]
    key = lambda p: math.hypot(p.GetPosition().x - o.x, p.GetPosition().y - o.y)
    return min(c, key=key) if c else None

DIRS = {"R": (1, 0), "L": (-1, 0), "U": (0, -1), "D": (0, 1)}
fps = {}
for ref, c in comps.items():
    lib, name = c["footprint"].split(":")
    path = PROJ + "/%s.pretty" % LIB if lib == LIB else "%s/%s.pretty" % (FPDIR, lib)
    fp = KC.load_footprint(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["tstamp"]))
    if hasattr(fp, "SetSheetname"):
        fp.SetSheetname("/")
        fp.SetSheetfile(NAME + ".kicad_sch")
    for k, v in c["fields"].items():
        if k in ("Footprint", "Value", "Reference"):
            continue
        KC.set_field(fp, k, v)
    # Bantam Tools 1.2.3 crashed on rev B's pads alone (15 December 2026): the same assert in cut_arc as on
    # 11 December. With every rounded-rectangle pad (the 1206, 2512 and SOIC library footprints) made a plain
    # rectangle the board loads; snapping the 2512's 0.249999 mm corner radius to 0.25 did not help, and nor
    # did leaving the 2512 pads out. Which rounded pad trips it was not found. PAD_ROUND=1 brings them back.
    if os.environ.get("PAD_ROUND", "0") != "1":
        for p_ in pads_of(fp):
            if p_.GetShape() == pcbnew.PAD_SHAPE_ROUNDRECT:
                p_.SetShape(pcbnew.PAD_SHAPE_RECT)
    board.Add(fp)
    fp.Reference().SetLayer(pcbnew.F_Fab)         # no silkscreen on a milled board
    for pad in pads_of(fp):
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netitem(n))
    def setup(rot, bottom):
        fp.SetOrientationDegrees(0)
        if fp.IsFlipped():
            KC.flip(fp)
        fp.SetPosition(P(0, 0))
        fp.SetOrientationDegrees(rot)
        if bottom:
            KC.flip(fp)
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
            pf = [p for p in pads_of(fp) if p.GetNetname() == first][0]
            po = [p for p in pads_of(fp) if p.GetNetname() != first][0]
            k = 0 if hv == "H" else 1
            if pad_xy(pf)[k] < pad_xy(po)[k]:
                ok = True
                break
    elif ref in CHIPS:                 # copper side; pin 1 goes to the corner named (seen from the plain side)
        x, y, corner, rows = CHIPS[ref]
        for rot in (0, 90, 180, 270):
            setup(rot, True)
            fp.SetPosition(P(x, y))
            p1, p2 = pad_xy(padof(fp, "1")), pad_xy(padof(fp, "2"))
            c = ("T" if p1[1] < y else "B") + ("L" if p1[0] < x else "R")
            along = "V" if abs(p2[0] - p1[0]) < 0.01 else "H"
            if os.environ.get("PLACE_DEBUG"):
                print(ref, rot, c, along, p1, p2)
            if c == corner and along == rows:
                ok = True
                break
    elif ref in MODS:                  # a module on header pins: (x, y) of its first pad, and its rotation
        x, y, rot = MODS[ref]
        setup(rot, False)
        fp.SetPosition(P(x, y))
        ok = True
    elif ref in TPS:                   # a test pin: one pad, at (x, y)
        setup(0, False)
        fp.SetPosition(P(*TPS[ref]))
        ok = True
    elif ref in HOLES:
        setup(0, False)
        fp.SetPosition(P(*HOLES[ref]))
        fp.Reference().SetVisible(False)
        ok = True
    if not ok:
        raise SystemExit("could not place %s" % ref)
    fps[ref] = fp

# ------------------------------------------------------------------ router
G = 0.2                                   # grid, mm
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
CLR, EPS = 0.4, float(os.environ.get("ROUTER_EPS", "-0.005"))
WIDTHS = (0.4, 0.6, 0.8, 1.4)                 # copper track widths in use
WIRE = 0.6                                # drawn width of a wire link on F.Cu
VIA_D, VIA_DRILL = 2.0, 0.9
# A hole where two links meet takes two wires: 1.3 mm fits two 22 or 24 AWG conductors. Its pad grows by 0.3 mm,
# which the router's 0.15 mm margin on the 0.4 mm clearance covers.
VIA2_D, VIA2_DRILL = 2.3, 1.3
# Link pads are soldered by hand with a wire in the hole, so they get more room than the 0.4 mm the end mill needs
# (control/pcb/CLAUDE.md, Layout): LINK_TRACK_GAP to another net's track and LINK_SMD_GAP to any surface-mount pad,
# copper edge to copper edge. The router sees a hole as LINK_KEEP_D across, which holds the first gap with margin
# for 0.8 mm tracks; the finished board is checked against both at the end of this script.
LINK_TRACK_GAP, LINK_SMD_GAP = 0.8, 1.0
LINK_KEEP_D = VIA2_D + 2 * (LINK_TRACK_GAP - CLR)
# A wire link is one straight preformed breadboard jumper (24 AWG, 0.51 mm, in a 0.9 mm hole), so its two
# holes sit a whole number of 0.1 in apart: the kit has 1 to 10 pitches, then 20, 30, 40 and 50.
LINK_PITCHES = list(range(1, int(os.environ.get("MAX_PITCH", "10")) + 1))
LINK_LENGTHS = [2.54 * k for k in LINK_PITCHES]
BENDY = set()                           # nets whose links are hand-cut insulated wire of any length and shape
EDGE = 0.6
WIDEN, ROOT_PAD = {}, {}
NETW = {n: 1.4 for n in ("/VM", "/PGND", "/+24V_IN", "/+12V_IN", "/BRAKE_M+", "/BRAKE_M-")}     # the brake current path, as on Core
NETW.update({n: 0.8 for n in ("/+5V", "/+5V_I")})                      # up to 1 A, U2's limit, on +5V
NETW.update({n: 0.6 for n in ("GND", "/GND_B", "/GND_S", "/GND_I")})     # the way back for it
NETW.update(eval(os.environ.get("NETW", "{}")))

netid = {}
def nid(name):
    if not name or name.startswith("unconnected-"):
        return -1
    if name not in netid:
        netid[name] = len(netid) + 1
    return netid[name]

from array import array
bot = {w: array("i", [0]) * (NX * NY) for w in WIDTHS}     # who may put a w-wide track centre here
top = array("i", [0]) * (NX * NY)
novia = bytearray(NX * NY)

def stamp(m, n, x0, y0, x1, y1, r=0):
    """Mark the rectangle (mm), grown by r with round corners, as belonging to net n."""
    X0, Y0, X1, Y1 = x0, y0, x1, y1
    x0, y0, x1, y1 = x0 - r, y0 - r, x1 + r, y1 + r
    ix0, ix1 = max(0, int(math.ceil(x0 / G - 1e-6))), min(NX - 1, int(math.floor(x1 / G + 1e-6)))
    iy0, iy1 = max(0, int(math.ceil(y0 / G - 1e-6))), min(NY - 1, int(math.floor(y1 / G + 1e-6)))
    for iy in range(iy0, iy1 + 1):
        base = iy * NX
        dy = max(Y0 - iy * G, iy * G - Y1, 0)
        for i in range(base + ix0, base + ix1 + 1):
            if r and dy:
                dx = max(X0 - (i - base) * G, (i - base) * G - X1, 0)
                if dx * dx + dy * dy > r * r + 1e-9:
                    continue
            v = m[i]
            if v == 0:
                m[i] = n
            elif v != n:
                m[i] = -1

def stamp_seg(m, n, ax, ay, bx, by, r):
    L = math.hypot(bx - ax, by - ay)
    steps = max(1, int(L / (G / 2)))
    rc = int(r / G) + 1
    r2 = r * r
    seen = set()
    for s in range(steps + 1):
        px, py = ax + (bx - ax) * s / steps, ay + (by - ay) * s / steps
        cx, cy = int(round(px / G)), int(round(py / G))
        if (cx, cy) in seen:
            continue
        seen.add((cx, cy))
        for iy in range(max(0, cy - rc), min(NY - 1, cy + rc) + 1):
            dy = iy * G - py
            for ix in range(max(0, cx - rc), min(NX - 1, cx + rc) + 1):
                dx = ix * G - px
                if dx * dx + dy * dy <= r2:
                    i = iy * NX + ix
                    v = m[i]
                    if v == 0:
                        m[i] = n
                    elif v != n:
                        m[i] = -1

def add_rect(n, x0, y0, x1, y1, on_top):
    for w, m in bot.items():
        r = CLR + w / 2 + EPS
        stamp(m, n, x0, y0, x1, y1, r)
    if on_top:
        r = CLR + WIRE / 2 + EPS
        stamp(top, n, x0 - r, y0 - r, x1 + r, y1 + r)

def add_seg(n, a, b, width, layer):
    if layer == 0:
        for w, m in bot.items():
            stamp_seg(m, n, a[0], a[1], b[0], b[1], width / 2 + CLR + w / 2 + EPS)
    else:
        stamp_seg(top, n, a[0], a[1], b[0], b[1], WIRE / 2 + 0.8 + WIRE / 2 + EPS)

# board edge
for m in list(bot.values()) + [top]:
    w = [k for k, v in bot.items() if v is m]
    r = EDGE + (w[0] / 2 if w else WIRE / 2)
    stamp(m, -1, -1, -1, W + 1, r - G / 2); stamp(m, -1, -1, H - r + G / 2, W + 1, H + 1)
    stamp(m, -1, -1, -1, r - G / 2, H + 1); stamp(m, -1, W - r + G / 2, -1, W + 1, H + 1)

padcell = {}                              # (ref, pad) -> (x, y)
for ref, fp in fps.items():
    for pad in pads_of(fp):
        x, y = pad_xy(pad)
        bb = pad.GetBoundingBox()
        x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
        tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if ref in HOLES:
            x0, y0, x1, y1 = x - 3.3, y - 3.3, x + 3.3, y + 3.3       # room for an M3 screw head (jrects.txt)
        if ref in HOLES:                      # the head is round
            for w, m in bot.items():
                stamp(m, -1, x, y, x, y, 3.3 + CLR + w / 2)
        else:
            add_rect(nid(pad.GetNetname()), x0, y0, x1, y1, tht)
        padcell.setdefault((ref, pad.GetNumber()), (x, y))      # a WAGO pole has three pads; the first is its rear pin
    # wire links and their holes stay clear of parts
    bb = KC.bbox(fp)
    x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
    if ref not in LINKS_UNDER:           # a module on header pins stands clear of the board: links may run under it
        for iy in range(max(0, int(math.ceil(y0 / G))), min(NY - 1, int(y1 / G)) + 1):
            for ix in range(max(0, int(math.ceil(x0 / G))), min(NX - 1, int(x1 / G)) + 1):
                novia[iy * NX + ix] = 1
        if not fp.IsFlipped():
            stamp(top, -1, x0, y0, x1, y1)
# no link holes at the board edge
for iy in range(NY):
    for ix in range(NX):
        x, y = ix * G, iy * G
        if x < 2.0 or y < 2.0 or x > W - 2.0 or y > H - 2.0:
            novia[iy * NX + ix] = 1
# ------------------------------------------------------------------ link holes keep clear of surface-mount pads
# A link hole's pad (VIA2_D across at most) stays LINK_SMD_GAP from every surface-mount pad's copper, edge to edge.
for ref, fp in fps.items():
    for pad in pads_of(fp):
        if pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        bb = pad.GetBoundingBox()
        r = LINK_SMD_GAP + VIA2_D / 2
        x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX - r, ToMM(bb.GetTop()) - OY - r, ToMM(bb.GetRight()) - OX + r, ToMM(bb.GetBottom()) - OY + r)
        for iy in range(max(0, int(math.ceil(y0 / G))), min(NY - 1, int(y1 / G)) + 1):
            for ix in range(max(0, int(math.ceil(x0 / G))), min(NX - 1, int(x1 / G)) + 1):
                novia[iy * NX + ix] = 1
def cells(x0, y0, x1, y1):
    return [int(math.ceil(x0 / G - 1e-6)), int(math.ceil(y0 / G - 1e-6)), int(math.floor(x1 / G + 1e-6)), int(math.floor(y1 / G + 1e-6))]
FENCES = {k: [cells(*r) for r in v] for k, v in FENCE_RECTS.items()}     # from placement.py: net -> rectangles it may not enter

novia = bytearray(b"\x01") * (NX * NY)       # no wire links on this board: 0 ohm resistors (JP) carry a net over others
# ------------------------------------------------------------------ the isolation gap
# A net is on the battery side if any of its pads is right of the gap's centre line. Each side's nets are fenced out of
# the other side and of the gap. Beside PS301 the gap is only the space between its pins 2 and 3.
psx, psy = pad_xy(padof(fps["PS301"], "2")), pad_xy(padof(fps["PS301"], "3"))
PS_Y = psx[1]
PS_L, PS_R = psx[0] + 0.9, psy[0] - 0.9
def gap_edges(y):
    return (PS_L, PS_R) if abs(y - PS_Y) <= PS_BAND else (XG - GAP / 2, XG + GAP / 2)
battery = set()
for ref, fp in fps.items():
    for pad in pads_of(fp):
        if pad.GetNetname() and pad_xy(pad)[0] > XG:
            battery.add(pad.GetNetname())
def in_zone(name, x, y, r=0.0):
    a, b = gap_edges(y)
    return x - r >= b - 0.01 if name in battery else x + r <= a + 0.01
for n_ in set(pinnet.values()):
    hw = NETW.get(n_, 0.4) / 2
    y0, y1 = PS_Y - PS_BAND, PS_Y + PS_BAND
    if n_ in battery:
        f_ = [(0, 0, XG + GAP / 2 + hw - 0.01, y0), (0, y0, PS_R + hw - 0.01, y1), (0, y1, XG + GAP / 2 + hw - 0.01, H)]
    else:
        f_ = [(XG - GAP / 2 - hw + 0.01, 0, W, y0), (PS_L - hw + 0.01, y0, W, y1), (XG - GAP / 2 - hw + 0.01, y1, W, H)]
    FENCES[n_] = FENCES.get(n_, []) + [cells(*r) for r in f_]
# Copper laid by hand (placement.py, FIXED): the tracks between To Logic's (J2) pads, closer than the router will go.
# The router starts from the last point instead of from the pad.
STUBS = []
STUB_PADS = []               # (net, x, y) of those pads: the clean-up steps below must see an end there, not a loose track
for i_, (n_, pin_, pts_, w_) in enumerate(FIXED):
    r_, p_ = pin_.split(".")
    assert pinnet.pop((r_, p_)) == n_
    pts_ = [tuple(q) for q in pts_]
    pts_[0] = padcell[(r_, p_)]
    STUB_PADS.append((n_, round(pts_[0][0], 3), round(pts_[0][1], 3)))
    key = ("S%d" % (i_ + 1), "1")
    padcell[key] = pts_[-1]; pinnet[key] = n_
    for a_, b_ in zip(pts_, pts_[1:]):
        STUBS.append((n_, a_, b_, w_, 0))
        add_seg(nid(n_), a_, b_, w_, 0)

SZ = NX * NY
def cell(xy):
    return int(round(xy[1] / G)) * NX + int(round(xy[0] / G))
if os.environ.get("DEBUG_CELLS"):          # "x,y x,y ...": who may route a 0.4 mm track through each point
    inv = {v: k for k, v in netid.items()}
    for q_ in os.environ["DEBUG_CELLS"].split():
        x_, y_ = [float(v) for v in q_.split(",")]
        v_ = bot[0.4][cell((x_, y_))]
        print("cell %5.1f,%5.1f: %s" % (x_, y_, "free" if v_ == 0 else "blocked" if v_ < 0 else inv.get(v_, v_)))

nets = {}
for (ref, pin), name in pinnet.items():
    if name.startswith("unconnected-") or ref.startswith("H") or (ref, pin) not in padcell:
        continue
    nets.setdefault(name, []).append((ref, pin))
# Wire links placed by hand (placement.py, LINKS): each end is a terminal the order file names as LKn.1 or LKn.2.
# The router brings copper to both ends and never joins them itself; the wire is added after it has run.
FORCED = [(n_, tuple(a_), tuple(b_)) for n_, a_, b_ in globals().get("LINKS", [])]
for i_, (n_, a_, b_) in enumerate(FORCED):
    for j_, q_ in enumerate((a_, b_)):
        assert abs(q_[0] / G - round(q_[0] / G)) < 1e-6 and abs(q_[1] / G - round(q_[1] / G)) < 1e-6, "link ends go on the %.1f mm grid" % G
        key = ("LK%d" % (i_ + 1), str(j_ + 1))
        padcell[key] = q_; pinnet[key] = n_
        nets.setdefault(n_, []).append(key)
        h_ = VIA2_D / 2 + LINK_TRACK_GAP - CLR          # a track of another net stays LINK_TRACK_GAP from the hole's pad
        # round, not a box: a track of another net may pass between the two holes of a link, under its wire
        for w_, m_ in bot.items():
            stamp_seg(m_, nid(n_), q_[0], q_[1], q_[0], q_[1], VIA2_D / 2 + LINK_TRACK_GAP + w_ / 2 + EPS)
        r_ = h_ + CLR + WIRE / 2 + EPS
        stamp(top, nid(n_), q_[0] - r_, q_[1] - r_, q_[0] + r_, q_[1] + r_)
    add_seg(nid(n_), a_, b_, WIRE, 1)
nets = {k: sorted(v, key=lambda p: padcell[p]) for k, v in nets.items() if len(v) > 1}
def span(pads):
    xs = [padcell[p][0] for p in pads]; ys = [padcell[p][1] for p in pads]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))
# tools/route_order.txt: routing order. A line is a net, or "net: REF.PIN REF.PIN ..." to route only those
# pads now (the first must already be connected, unless it is the net's first line). "*" stands for every
# net not named, shortest first. Lines after "---" are the ones the order search may shuffle.
def read_order(path):
    head, tail, cur = [], [], None
    for l in open(path):
        l = l.split("#")[0].strip()
        if l == "---":
            cur = tail
        elif l:
            (head if cur is None else cur).append(l)
    return head, tail
def expand(lines):
    """order lines -> list of (net, [pads], [waypoints])"""
    named = set(l.split(":")[0].split("@")[0].strip() for l in lines)
    rest = sorted([n for n in nets if n not in named], key=lambda n: span(nets[n]))
    out, seen, reps = [], {}, {}
    for l in lines:
        for item in (rest if l == "*" else [l]):
            item, _, wp = item.partition("|")
            name, _, pads = item.partition(":")
            name, _, wov = name.strip().partition("@")
            wov = float(wov) if wov else None            # "net@0.4: ..." routes this piece at that width
            wps = [tuple(float(v) for v in q.split(",")) for q in wp.split()]
            got = seen.setdefault(name, [])
            rp = reps.setdefault(name, [])            # one pad from each separately routed piece of the net
            tee = "~" in pads.split()                # "net: REF.PIN ~" ends on the net's existing copper, wherever nearest
            if pads.strip():
                pl = []
                for q in pads.split():       # "R5" is every pad of R5 on this net, "J2.4" is one pad
                    if q != "~":
                        pl += [tuple(q.split("."))] if "." in q else [k for k in nets[name] if k[0] == q]
                if pl[0] not in got and not tee:
                    rp.append(pl[0])
            else:
                pl = rp + [q for q in nets[name] if q not in got]
                reps[name] = rp = pl[:1]
            for q in pl:
                assert q in nets[name], (name, q)
                if q not in got:
                    got.append(q)
            if len(pl) > 1 or tee:
                out.append((name, pl + ([("~",)] if tee else []), wps, wov))
    for name in nets:
        assert sorted(seen.get(name, [])) == sorted(nets[name]), "order file leaves part of %s unrouted" % name
    return out
HEAD, TAIL = read_order(os.environ.get("ROUTE_ORDER") or PROJ + "/tools/route_order.txt")
# tools/route_waypoints.txt: "net x y x y ..." makes that net's copper pass through the points (mm)
waypoints = {}
if os.path.exists(PROJ + "/tools/route_waypoints.txt"):
    for l in open(PROJ + "/tools/route_waypoints.txt"):
        l = l.split("#")[0].split()
        if l:
            v = [float(x) for x in l[1:]]
            waypoints.setdefault(l[0], []).extend(zip(v[0::2], v[1::2]))
fences = {}

import subprocess, tempfile
work = os.environ.get("ROUTER_WORK") or tempfile.mkdtemp()
exe = os.path.join(work, "router")
subprocess.check_call(["cc", "-O3", "-w"] + os.environ.get("ROUTER_CFLAGS", "").split() + [ "-o", exe, os.path.join(os.path.dirname(os.path.abspath(__file__)), "router.c"), "-lm"])
for k, w in enumerate(WIDTHS):
    bot[w].tofile(open(os.path.join(work, "hard%d.bin" % k), "wb"))
top.tofile(open(os.path.join(work, "hardtop.bin"), "wb"))
array("i", list(novia)).tofile(open(os.path.join(work, "novia.bin"), "wb"))
# cells where a 0.4 mm track would run 0.79 to 1.10 mm from another net's pad, a gap the 1/32" end mill cuts alone
# (control/pcb/CLAUDE.md, Layout): the tidy pass pays extra for them
mill_ = array("i", [0]) * (NX * NY)
for fp in fps.values():
    for pad in pads_of(fp):
        bb = pad.GetBoundingBox(); n_ = nid(pad.GetNetname()) or -1
        x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
        for iy in range(max(0, int((y0 - 1.5) / G)), min(NY - 1, int((y1 + 1.5) / G)) + 1):
            for ix in range(max(0, int((x0 - 1.5) / G)), min(NX - 1, int((x1 + 1.5) / G)) + 1):
                d_ = math.hypot(max(x0 - ix * G, 0, ix * G - x1), max(y0 - iy * G, 0, iy * G - y1)) - 0.2
                if 0.74 < d_ < 1.14:
                    v_ = mill_[iy * NX + ix]
                    mill_[iy * NX + ix] = n_ if v_ in (0, n_) else -1
mill_.tofile(open(os.path.join(work, "mill.bin"), "wb"))
with open(os.path.join(work, "jrects.txt"), "w") as f_:        # what a 0 ohm jumper has to keep clear of (router.c, jload)
    for ref, fp in fps.items():
        bb = KC.bbox(fp)
        box = lambda b_: "%.3f %.3f %.3f %.3f" % (ToMM(b_.GetLeft()) - OX, ToMM(b_.GetTop()) - OY, ToMM(b_.GetRight()) - OX, ToMM(b_.GetBottom()) - OY)
        if ref in HOLES:
            x_, y_ = HOLES[ref]
            f_.write("3 -1 %.3f %.3f %.3f %.3f\n" % (x_ - 3.3, y_ - 3.3, x_ + 3.3, y_ + 3.3))
            continue
        if fp.IsFlipped():
            f_.write("2 -1 %s\n" % box(bb))
        for pad in pads_of(fp):
            f_.write("%d %d %s\n" % (0 if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else 1, nid(pad.GetNetname()), box(pad.GetBoundingBox())))
with open(os.path.join(work, "pads.txt"), "w") as f_:          # every pad to be joined, for the router's rip-up pass
    for n_ in nets:
        for q_ in nets[n_]:
            f_.write("%s %d %d %d\n" % (n_.replace(" ", "_"), nid(n_), WIDTHS.index(NETW.get(n_, 0.4)), cell(padcell[q_])))
def write_in(path, entries):
    used = set()
    with open(path, "w") as f:
        f.write("%d %d %g %g %g %g %g %g\n" % (NX, NY, G, CLR, EPS, WIRE, 0.8, LINK_KEEP_D))
        f.write("%d 0.3 %s %s %g\n" % (int(os.environ.get("ROUTER_ITERS", "0")), os.environ.get("ROUTER_PGROW", "1.15"), os.environ.get("ROUTER_HINC", "0.2"), float(os.environ.get("ROUTER_VIA", "6000"))))
        f.write("%d %s\n" % (len(LINK_LENGTHS), " ".join("%g" % v for v in LINK_LENGTHS)))
        f.write("%d %s\n" % (len(WIDTHS), " ".join("%g" % w for w in WIDTHS)))
        f.write("%d\n" % len(entries))
        for name, pl, wps, wov in entries:
            fr = FENCES.get(name, [])
            if name not in used:
                wps = wps + waypoints.get(name, [])
                used.add(name)
            # with waypoints the copper runs first pad, the points in order, then the other pads
            terms = [cell(padcell[pl[0]])] + [cell(w) for w in wps] + [-1 if q == ("~",) else cell(padcell[q]) for q in pl[1:]]
            f.write("%s %d %d %d %d %d %s %d %s\n" % (name.replace(" ", "_"), nid(name), WIDTHS.index(wov or NETW.get(name, 0.4)), 1 if wps else 0, 1 if name in BENDY else 0, len(terms),
                                                " ".join(str(t) for t in terms), len(fr),
                                                " ".join(" ".join(str(v) for v in r) for r in fr)))
# tools/routes.txt is the finished routing, as tools/search_routes.sh left it: each net's grid cells. The build lays
# exactly that. Without the file the nets are laid once, in the order file's order, which leaves some open.
ROUTES = os.path.abspath(PROJ + "/tools/routes.txt")
def run_router(tag, entries):
    write_in(os.path.join(work, tag + ".in"), entries)
    env = dict(os.environ)
    if os.path.exists(ROUTES):
        env.update(ROUTER_LOAD=ROUTES, ROUTER_RIPUP="0", ROUTER_ROUNDS="0", ROUTER_POLISH="0", ROUTER_NOSMOOTH="1")
    r = subprocess.run([exe, work, tag + ".in", tag + ".out"], stderr=subprocess.PIPE, universal_newlines=True, env=env)
    if r.returncode:
        raise SystemExit("router failed:\n" + r.stderr)
    unrouted = sum(int(l.split(":")[1].split()[0]) for l in r.stderr.split("\n") if l.startswith("UNROUTED") and "connections" in l and ":" in l)
    nl = 0
    for line in open(os.path.join(work, tag + ".out")):
        if line.startswith("NET") or line.startswith("END"):
            continue
        u = [int(x) for x in line.split()]
        nl += sum(1 for k in range(len(u) - 1) if u[k] >= SZ and u[k + 1] >= SZ and (k == 0 or u[k - 1] < SZ))
    return unrouted, nl, r.stderr

if os.environ.get("EXPLORE"):              # tools/search_routes.sh: write the router's input and stop
    import json
    order = [e[0] for e in expand(HEAD + TAIL)]
    write_in(os.path.join(work, "router.in"), expand(HEAD + TAIL))
    json.dump(dict(W=W,H=H,G=G,NX=NX,SZ=SZ,order=order,pads=[(r,p.GetNumber(),p.GetNetname(),pad_xy(p),[ToMM(v) for v in (p.GetBoundingBox().GetLeft(),p.GetBoundingBox().GetTop(),p.GetBoundingBox().GetRight(),p.GetBoundingBox().GetBottom())],p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD) for r,f in fps.items() for p in pads_of(f)],bb={r:[ToMM(v) for v in (KC.bbox(f).GetLeft(),KC.bbox(f).GetTop(),KC.bbox(f).GetRight(),KC.bbox(f).GetBottom())]+[f.IsFlipped()] for r,f in fps.items()},netw=NETW),open(os.environ["EXPLORE"],"w"))
    os._exit(0)
t0 = time.time()
NSEARCH = int(os.environ.get("ROUTE_SEARCH", "0"))
if NSEARCH:
    import random
    from concurrent.futures import ThreadPoolExecutor
    random.seed(int(os.environ.get("ROUTE_SEED", "1")))
    def trial(k):
        t = TAIL[:]
        if k:
            random.Random(k * 7919 + int(os.environ.get("ROUTE_SEED", "1"))).shuffle(t)
        u, l, _ = run_router("s%d" % k, expand(HEAD + t))
        return (u, l, k, t)
    with ThreadPoolExecutor(8) as ex:
        res = sorted(ex.map(trial, range(NSEARCH)))
    print("search: best (unrouted, links) =", res[0][:2], " as given =", [r[:2] for r in res if r[2] == 0][0], " %.0f s" % (time.time() - t0))
    TAIL = res[0][3]
    print("best tail:", " ".join(TAIL))
# A pad that later routes box in cannot always be reached even by a wire link. When that happens,
# route that net earlier and try again.
promoted = []
best = None
for attempt in range(int(os.environ.get("ROUTE_PROMOTE", "1"))):
    i = HEAD.index("*")
    entries = expand(HEAD[:i] + [p for p in promoted if p not in TAIL] + HEAD[i:] + TAIL)
    unrouted, nlinks, log = run_router("router", entries)
    if best is None or (unrouted, nlinks) < best[0]:
        best = ((unrouted, nlinks), list(promoted), list(TAIL))
    bad = []
    for l in log.split("\n"):
        if l.startswith("UNROUTED") and "connections" in l:
            nm = [n for n in nets if n.replace(" ", "_") == l.split()[1].rstrip(":")][0]
            if nm not in bad:
                bad.append(nm)
    if not bad:
        break
    b0 = bad[attempt % len(bad)]
    if b0 in TAIL:
        TAIL.remove(b0); TAIL.insert(0, b0)
    elif b0 in promoted:
        promoted.remove(b0); promoted.insert(0, b0)
    else:
        promoted.append(b0)
(_, promoted, TAIL) = best
i = HEAD.index("*")
entries = expand(HEAD[:i] + [p for p in promoted if p not in TAIL] + HEAD[i:] + TAIL)
unrouted, nlinks, log = run_router("router", entries)
print("router: %.0f s; unrouted connections: %d; wire links: %d; routed early: %s; tail: %s" % (time.time() - t0, unrouted, nlinks, promoted, TAIL))
for l in log.split("\n"):
    if "UNROUTED" in l or "blocked" in l:
        print("  ", l)
order = [e[0] for e in entries]

tracks = []        # (net, (x1, y1), (x2, y2), width, layer)
vias = []          # (net, (x, y))
links = {}
def xy(c): return ((c % NX) * G, (c // NX) * G)
cur = None
for line in open(os.path.join(work, "router.out")):
    line = line.strip()
    if line.startswith("NET "):
        cur = order[int(line.split()[-1])]
        curw = entries[int(line.split()[-1])][3] or NETW.get(cur, 0.4)
        continue
    if not line or line == "END":
        continue
    path = [divmod(int(u), SZ) for u in line.split()]
    w0 = curw
    n = nid(cur)
    def width_at(layer, c):
        if layer:
            return WIRE
        v = bot[w0][c]
        return w0 if (v == 0 or v == n) else 0.4
    run = [path[0]]
    for k in range(1, len(path) + 1):
        brk = k == len(path)
        if not brk:
            (l0, c0), (l1, c1) = path[k - 1], path[k]
            if l0 != l1:
                vias.append((cur, xy(c0)))
                brk = True
            elif len(run) >= 2 and (c1 - c0 != run[-1][1] - run[-2][1] or width_at(l1, c1) != width_at(l0, c0)):
                brk = True
            elif len(run) == 1 and width_at(l1, c1) != width_at(l0, c0) and False:
                brk = True
        if brk:
            if len(run) >= 2:
                wseg = min(width_at(l, c) for l, c in run) if not run[0][0] else WIRE
                if run[0][0]:                    # a link: [first hole, last point so far, length]
                    a, b = xy(run[0][1]), xy(run[-1][1])
                    L = math.hypot(a[0] - b[0], a[1] - b[1])
                    links.setdefault(cur, []).append([a, b, L])      # each link is its own straight jumper
                tracks.append((cur, xy(run[0][1]), xy(run[-1][1]), wseg, run[0][0]))
            if k < len(path):
                run = [path[k]] if path[k - 1][0] != path[k][0] else [path[k - 1], path[k]]
        else:
            run.append(path[k])
tracks += STUBS
for n_, a_, b_ in FORCED:                # the hand-placed links, drawn like the router's own
    tracks.append((n_, a_, b_, WIRE, 1))
    vias.append((n_, a_)); vias.append((n_, b_))
    links.setdefault(n_, []).append([a_, b_, math.hypot(a_[0] - b_[0], a_[1] - b_[1])])
for name in nets:                        # short stub from the grid point to the true pad centre
    for p in nets[name]:
        g, c = xy(cell(padcell[p])), padcell[p]
        if abs(g[0] - c[0]) > 1e-4 or abs(g[1] - c[1]) > 1e-4:
            tracks.append((name, g, c, 0.4, 0))
print("wire links by net: %s" % {k: len(v) for k, v in links.items()})
for k, v in links.items():
    for a, b, L in v:
        if k in BENDY:
            print("  link %-12s %5.1f,%5.1f to %5.1f,%5.1f  %6.1f mm of hand-cut wire" % (k, a[0], a[1], b[0], b[1], L))
            continue
        p = min(LINK_PITCHES, key=lambda q: abs(q * 2.54 - L))
        assert abs(L - p * 2.54) < 0.2, (k, a, b, L)
        print("  link %-12s %5.1f,%5.1f to %5.1f,%5.1f  %6.2f mm = %d pitches (%+.2f mm)" % (k, a[0], a[1], b[0], b[1], L, p, L - p * 2.54))

# tidy: one hole where two links meet, and no stubs that end in mid-air
vias = sorted(set(vias))
def on_track(name, q, skip):
    for t in tracks:
        if t is skip or t[0] != name or t[4] != skip[4]:
            continue
        (ax, ay), (bx, by) = t[1], t[2]
        L2 = (bx - ax) ** 2 + (by - ay) ** 2
        if L2 < 1e-9:
            continue
        u = ((q[0] - ax) * (bx - ax) + (q[1] - ay) * (by - ay)) / L2
        if -1e-6 <= u <= 1 + 1e-6 and math.hypot(ax + u * (bx - ax) - q[0], ay + u * (by - ay) - q[1]) < 1e-3:
            return True
    return False
fixed = set((n_, round(x, 3), round(y, 3)) for n_, (x, y) in vias)
fixed |= set((pinnet[q], round(padcell[q][0], 3), round(padcell[q][1], 3)) for q in padcell if q in pinnet) | set(STUB_PADS)
def in_own_pad(name, q):
    return any(pinnet.get(k) == name and abs(q[0] - v[0]) < 0.3 and abs(q[1] - v[1]) < 0.3 for k, v in padcell.items())
while True:
    keep = [t for t in tracks if t[4] or math.hypot(t[1][0] - t[2][0], t[1][1] - t[2][1]) > 2.0 or      # copper stubs up to 2 mm that end in mid-air go
            all((t[0], round(q[0], 3), round(q[1], 3)) in fixed or on_track(t[0], q, t) or in_own_pad(t[0], q) for q in (t[1], t[2]))]
    if len(keep) == len(tracks):
        break
    tracks = keep

# where one track ends on the middle of another, split the other so KiCad sees a proper junction
pts = {}
for name, a, b, w, layer in tracks:
    for q in (a, b):
        pts.setdefault((name, layer), set()).add((round(q[0], 3), round(q[1], 3)))
split = []
for t in tracks:
    name, (ax, ay), (bx, by), w, layer = t
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    cuts = []
    if L2 > 1e-9:
        for q in pts[(name, layer)]:
            u = ((q[0] - ax) * (bx - ax) + (q[1] - ay) * (by - ay)) / L2
            if 1e-4 < u < 1 - 1e-4 and math.hypot(ax + u * (bx - ax) - q[0], ay + u * (by - ay) - q[1]) < 1e-3:
                cuts.append((u, q))
    prev = (ax, ay)
    for u, q in sorted(cuts):
        split.append((name, prev, q, w, layer)); prev = q
    split.append((name, prev, (bx, by), w, layer))
tracks = split

# ------------------------------------------------------------------ straighten the jogs
# The router works on a 0.2 mm grid at 0 and 45 degrees, so a track that has to run at any other angle comes
# out as a staircase of short pieces. Rev A's staircases milled rough: the gap beside them was not one clean
# pass (README, Errata, 11 December 2026). Here every run of two or more short pieces is replaced by one
# straight track from the run's first point to its last, wherever that keeps full clearance. Off on this board
# (JOG_MAX 0): tools/tidy_routes.sh leaves no staircases, and this would put tracks at odd angles. A single short
# diagonal between two long legs is left alone: that is one bend, and the next step rounds its corners.
JOG_MAX = float(os.environ.get("JOG_MAX", "0"))          # mm: a piece this long or shorter is part of a jog
def _len(t):
    return math.hypot(t[1][0] - t[2][0], t[1][1] - t[2][1])
def _pt_seg(q, a, b):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    u = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(a[0] + u * (b[0] - a[0]) - q[0], a[1] + u * (b[1] - a[1]) - q[1])
def _straight_ok(name, w, a, b, skip):
    n = nid(name)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    m = bot[w if w in bot else 0.4]
    if any(on != name and _pt_seg(q, a, b) < VIA2_D / 2 + LINK_TRACK_GAP + w / 2 for on, q in vias):
        return False
    lo, hi = (min(a[0], b[0]) - 2.5, min(a[1], b[1]) - 2.5), (max(a[0], b[0]) + 2.5, max(a[1], b[1]) + 2.5)
    near = [t for t in tracks if t[0] != name and not t[4] and max(t[1][0], t[2][0]) > lo[0] and min(t[1][0], t[2][0]) < hi[0]
            and max(t[1][1], t[2][1]) > lo[1] and min(t[1][1], t[2][1]) < hi[1]]
    for k in range(int(L / 0.1) + 2):
        u = min(1.0, k * 0.1 / L) if L else 0.0
        q = (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
        v = m[cell(q)]
        if v != 0 and v != n:                                  # too near another net's pad, a hole or the edge
            return False
        for on, oa, ob, ow, ol in near:
            if _pt_seg(q, oa, ob) < w / 2 + ow / 2 + CLR + 0.05:
                return False
    return True
_fixed = set((pinnet[q], round(padcell[q][0], 3), round(padcell[q][1], 3)) for q in padcell if q in pinnet) | set(STUB_PADS)
def _k(name, q):
    return (name, round(q[0], 3), round(q[1], 3))
straightened = 0
while True:
    ends = {}
    for i, t in enumerate(tracks):
        if not t[4]:
            ends.setdefault(_k(t[0], t[1]), []).append(i)
            ends.setdefault(_k(t[0], t[2]), []).append(i)
    def free(k):                                               # a plain bend: two tracks meet, no pad, no junction
        return len(ends[k]) == 2 and k not in _fixed and tracks[ends[k][0]][3] == tracks[ends[k][1]][3]
    done = False
    for i, t in enumerate(tracks):
        if t[4] or _len(t) > JOG_MAX:
            continue
        run, pts = [i], [t[1], t[2]]
        for side in (0, 1):                                    # grow the run of short pieces both ways
            while True:
                q = pts[0] if side == 0 else pts[-1]
                k = _k(t[0], q)
                if not free(k):
                    break
                j = [x for x in ends[k] if x not in run]
                if len(j) != 1 or _len(tracks[j[0]]) > JOG_MAX:
                    break
                o = tracks[j[0]]
                far = o[2] if _k(t[0], o[1]) == k else o[1]
                run.append(j[0])
                pts = [far] + pts if side == 0 else pts + [far]
        if len(run) < 2:
            continue
        a, b = pts[0], pts[-1]
        # the run's points all within 0.05 mm of the straight line: nothing to gain
        if max(_pt_seg(q, a, b) for q in pts) < 0.05 and len(run) < 2:
            continue
        if _straight_ok(t[0], t[3], a, b, run):
            tracks = [x for n_, x in enumerate(tracks) if n_ not in run] + [(t[0], a, b, t[3], 0)]
            straightened += len(run) - 1
            done = True
            break
    if not done:
        break
_holes = set(_k(v_, q_) for v_, q_ in vias)
# pieces that now lie in one line become one track, so the corner step sees its true legs
while True:
    ends = {}
    for i, t in enumerate(tracks):
        if not t[4]:
            ends.setdefault(_k(t[0], t[1]), []).append(i)
            ends.setdefault(_k(t[0], t[2]), []).append(i)
    done = False
    for k, e in ends.items():
        if len(e) != 2 or k in _fixed or k in _holes:           # a link hole on a straight track stays a joint
            continue
        ti, tj = tracks[e[0]], tracks[e[1]]
        if ti[3] != tj[3]:
            continue
        q = (k[1], k[2])
        a = ti[2] if _k(ti[0], ti[1]) == k else ti[1]
        b = tj[2] if _k(tj[0], tj[1]) == k else tj[1]
        if _pt_seg(q, a, b) < 0.01 and math.hypot(a[0] - b[0], a[1] - b[1]) > max(_len(ti), _len(tj)):
            tracks = [x for n_, x in enumerate(tracks) if n_ not in e] + [(ti[0], a, b, ti[3], 0)]
            done = True
            break
    if not done:
        break
print("jogs: %d short pieces straightened" % straightened)

# ------------------------------------------------------------------ widen the supplies
FINE = {"U4", "U401", "R203"}            # a narrower gap beside these pads already brings the 1/64" end mill to the spot; check_gaps confirms it
def _in_pad(name, a, b):
    """True for a piece that lies on one of its own net's pads: its width changes nothing."""
    for (r_, k_), c_ in padcell.items():
        if pinnet.get((r_, k_)) == name:
            for pad in pads_of(fps[r_]):
                bb = pad.GetBoundingBox()
                if pad.GetNetname() == name and all(ToMM(bb.GetLeft()) - OX <= q[0] <= ToMM(bb.GetRight()) - OX and ToMM(bb.GetTop()) - OY <= q[1] <= ToMM(bb.GetBottom()) - OY for q in (a, b)):
                    return True
    return False
def _mill_ok(name, w, a, b):
    """No pad of another net left with a gap that the 1/32" end mill cuts alone (control/pcb/CLAUDE.md, Layout)."""
    for ref, fp in fps.items():
        for pad in pads_of(fp):
            if ref in HOLES or ref in FINE or pad.GetNetname() == name:
                continue
            bb = pad.GetBoundingBox()
            x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
            d = min(_pt_seg(q, a, b) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
            d = min([d] + [math.hypot(max(x0 - q[0], 0, q[0] - x1), max(y0 - q[1], 0, q[1] - y1)) for q in (a, b)]) - w / 2
            if 0.78 < d < 1.11:
                if os.environ.get('WHY'): print('WHY', name, w, a, b, ref, round(d, 2))
                return False
    return True
# One width from pad to pad: a stretch between two pads, link holes or junctions is wide only if all of it can be.
for n_ in WIDEN:
    ends = {}
    for i, t in enumerate(tracks):
        if t[0] == n_ and not t[4]:
            for q in (t[1], t[2]):
                ends.setdefault(_k(n_, q), []).append(i)
    stop = _fixed | set(_k(v_, q_) for v_, q_ in vias)
    todo = set(i for e in ends.values() for i in e)
    while todo:
        run, grow = set(), [min(todo)]
        while grow:
            i = grow.pop()
            if i in run:
                continue
            run.add(i)
            for q in (tracks[i][1], tracks[i][2]):
                k = _k(n_, q)
                if k not in stop and len(ends[k]) == 2:
                    grow += ends[k]
        todo -= run
        for w_ in (WIDEN[n_],):                            # the widest that holds all the way along
            if all(_len(tracks[i]) < 1e-6 or _in_pad(n_, tracks[i][1], tracks[i][2]) or (_straight_ok(n_, w_, tracks[i][1], tracks[i][2], [i]) and _mill_ok(n_, w_, tracks[i][1], tracks[i][2])) for i in run):
                for i in run:
                    t = tracks[i]
                    tracks[i] = (t[0], t[1], t[2], w_, 0)
                break
        else:
            if os.environ.get("WHY"):
                for i in run:
                    t = tracks[i]
                    if _len(t) > 2:
                        print("WHY %s (%.1f, %.1f)-(%.1f, %.1f) room %s mill %s" % (n_, *t[1], *t[2], _straight_ok(n_, 0.6, t[1], t[2], [i]), _mill_ok(n_, 0.6, t[1], t[2])))
# From the pad a ground comes in at, its width may only go down, and only once: a branch that has to start at 0.4 mm stays
# 0.4 mm to its last part, so no track goes thin and then wide again (Zeke, 28 December 2026: every change of width is
# to be intentional).
def _pads_at(name, q):
    r = []
    for ref, fp in fps.items():
        for pad in pads_of(fp):
            bb = pad.GetBoundingBox()
            if pad.GetNetname() == name and ToMM(bb.GetLeft()) - OX <= q[0] <= ToMM(bb.GetRight()) - OX and ToMM(bb.GetTop()) - OY <= q[1] <= ToMM(bb.GetBottom()) - OY:
                r.append((ref, pad.GetNumber()))
    return r
WIDTH_CHANGES = []
# A wide track that only feeds thin ones goes thin where it leaves the main track, not halfway along.
again = True
while again:
    again = False
    for n_ in WIDEN:
        ends = {}
        for i, t in enumerate(tracks):
            if t[0] == n_ and not t[4]:
                for q in (t[1], t[2]):
                    ends.setdefault(_k(n_, q), []).append(i)
        for k, e in ends.items():
            wide = [i for i in e if tracks[i][3] > 0.5]
            if len(wide) == 1 and len(e) > 1 and not _pads_at(n_, k[1:]):
                t = tracks[wide[0]]
                tracks[wide[0]] = (t[0], t[1], t[2], 0.4, 0)
                again = True
for n_ in WIDEN:
    mine = [i for i, t in enumerate(tracks) if t[0] == n_ and not t[4]]
    at = {}
    for i in mine:
        for q in (tracks[i][1], tracks[i][2]):
            for k in [_k(n_, q)] + _pads_at(n_, q):
                at.setdefault(k, []).append(i)
    done, todo = {}, [(ROOT_PAD[n_], WIDEN[n_])]
    seen_ = set()
    while todo:
        k, w_ = todo.pop()
        if k in seen_:
            continue
        seen_.add(k)
        for i in at.get(k, []):
            if i in done:
                continue
            t = tracks[i]
            inside = _in_pad(n_, t[1], t[2])
            own = w_ if inside else min(w_, t[3])
            done[i] = own
            if own < w_ - 1e-6:
                WIDTH_CHANGES.append((n_, k if len(k) == 2 else (round(k[1], 1), round(k[2], 1)), w_, own))
            tracks[i] = (t[0], t[1], t[2], 0.4 if inside else own, 0)
            for q in (t[1], t[2]):
                todo += [(k2, own) for k2 in [_k(n_, q)] + _pads_at(n_, q)]
    assert len(done) == len(mine), (n_, len(done), len(mine))
for c_ in WIDTH_CHANGES:
    print("width change: %s at %s, %.1f to %.1f mm" % c_)
for n_ in WIDEN:
    ln = [(_len(t), t[3]) for t in tracks if t[0] == n_ and not t[4]]
    print("width: %s %.0f mm at %.1f mm, %.0f mm at 0.4 mm" % (n_, sum(l for l, w in ln if w > 0.5), WIDEN[n_], sum(l for l, w in ln if w < 0.5)))
# A net the router lays wide must be wide all the way: it drops to 0.4 mm where another net's pad is in the way, and a neck
# in a supply track is a mistake (Zeke, 28 December 2026). Move the pad or the track until this lists nothing.
for t in tracks:
    if t[0] in NETW and not t[4] and t[3] < NETW[t[0]] - 1e-6 and _len(t) > 1.0:
        print("NECK: %s is %.1f mm wide from (%.1f, %.1f) to (%.1f, %.1f)" % (t[0], t[3], *t[1], *t[2]))

# Two diagonals on the 0.2 mm grid can lie 0.99 mm apart, 0.01 mm short for a 0.8 mm track beside a 0.4 mm one:
# the nets the router lays at 0.8 mm are cut at 0.77 mm.
tracks[:] = [(t[0], t[1], t[2], 0.77, t[4]) if t[0] in NETW and not t[4] and abs(t[3] - 0.8) < 1e-6 else t for t in tracks]

# ------------------------------------------------------------------ round the corners
# Where exactly two copper tracks of one net meet at an angle, the corner is replaced by an arc tangent to
# both. The radius is CORNER_R where there is room and shrinks, down to CORNER_MIN, where the legs are short
# or the arc would come within clearance of another net's copper or leave the net's zone. Junctions of three
# tracks, pads, link holes and corners that cannot take even the smallest arc stay as they are.
CORNER_R = float(os.environ.get("CORNER_R", "1.5"))
CORNER_MIN = 0.3
CORNER_CHORD = 0.3           # mm, about how long each straight piece of a corner is
arcs = []          # (net, start, mid, end, width)
tracks = [list(t) for t in tracks]
def key3(name, q):
    return (name, round(q[0], 3), round(q[1], 3))
meet = {}
for i, (name, a, b, w, layer) in enumerate(tracks):
    if not layer:
        meet.setdefault(key3(name, a), []).append((i, 1))
        meet.setdefault(key3(name, b), []).append((i, 2))
no_round = set(key3(n_, q) for n_, q in vias) | set(key3(pinnet[q], padcell[q]) for q in padcell if q in pinnet)
def seg_dist(q, a, b):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    u = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(a[0] + u * (b[0] - a[0]) - q[0], a[1] + u * (b[1] - a[1]) - q[1])
def arc_points(c, r, p1, p2, n=12):
    a1, a2 = math.atan2(p1[1] - c[1], p1[0] - c[0]), math.atan2(p2[1] - c[1], p2[0] - c[0])
    d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi          # the short way round
    return [(c[0] + r * math.cos(a1 + d * k / n), c[1] + r * math.sin(a1 + d * k / n)) for k in range(n + 1)]
arc_poly = []      # (net, width, points) of the arcs, in the order of arcs
# All corners are rounded together, each at the largest radius its legs allow, and then the ones that come too near
# something shrink until nothing does. Taking them one by one left a bundle of tracks half round and half sharp: a
# corner could not be rounded while its neighbour still was not.
padrects = []
for ref, fp in fps.items():
    for pad in pads_of(fp):
        bb = pad.GetBoundingBox()
        padrects.append((pad.GetNetname() if ref not in HOLES else "", ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY))
corners = []
for k3, ends in sorted(meet.items()):
    if len(ends) != 2 or k3 in no_round:
        continue
    (i, ei), (j, ej) = ends
    ti, tj = tracks[i], tracks[j]
    PC, A, B = ti[ei], ti[3 - ei], tj[3 - ej]
    La, Lb = math.hypot(A[0] - PC[0], A[1] - PC[1]), math.hypot(B[0] - PC[0], B[1] - PC[1])
    if ti[3] != tj[3] or La < 1e-6 or Lb < 1e-6:
        continue
    u = ((A[0] - PC[0]) / La, (A[1] - PC[1]) / La)
    v = ((B[0] - PC[0]) / Lb, (B[1] - PC[1]) / Lb)
    theta = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))      # angle between the two legs at the corner
    if math.pi - theta < math.radians(8):                      # as good as straight
        continue
    corners.append(dict(net=k3[0], w=ti[3], pc=PC, u=u, v=v, th=theta, e=((i, ei), (j, ej)),
                        r=min(CORNER_R, 0.48 * min(La, Lb) * math.tan(theta / 2))))
def bend(c):
    """The rounded corner as the points it is written with; a corner with no radius is its point alone."""
    if c["r"] < CORNER_MIN:
        c["r"] = 0
        return [c["pc"]]
    r, t, PC, u, v = c["r"], c["r"] / math.tan(c["th"] / 2), c["pc"], c["u"], c["v"]
    bl = math.hypot(u[0] + v[0], u[1] + v[1])
    C = (PC[0] + (u[0] + v[0]) / bl * r / math.sin(c["th"] / 2), PC[1] + (u[1] + v[1]) / bl * r / math.sin(c["th"] / 2))
    return arc_points(C, r, (PC[0] + u[0] * t, PC[1] + u[1] * t), (PC[0] + v[0] * t, PC[1] + v[1] * t), max(2, 2 * math.ceil(r * (math.pi - c["th"]) / CORNER_CHORD / 2)))
def seg_seg(a, b, c, d):
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))
def rect_dist(q, x0, y0, x1, y1):
    return math.hypot(max(x0 - q[0], 0, q[0] - x1), max(y0 - q[1], 0, q[1] - y1))
for c in corners:
    x, y = c["pc"]
    c["r0"] = c["r"]
    c["pads"] = [k[1:] for k in padrects if k[0] != c["net"] and rect_dist((x, y), *k[1:]) < 3]
    c["vias"] = [q for n_, q in vias if n_ != c["net"] and math.hypot(q[0] - x, q[1] - y) < 5]
    c["trk"] = [i for i, t in enumerate(tracks) if t[0] != c["net"] and not t[4] and seg_dist((x, y), t[1], t[2]) < 3.5]
    c["near"] = [d for d in corners if d["net"] != c["net"] and math.hypot(d["pc"][0] - x, d["pc"][1] - y) < 5]
while True:
    leg = [[t[0], t[1], t[2], t[3], t[4]] for t in tracks]
    for c in corners:
        c["p"] = bend(c)
        for (i, e), q in zip(c["e"], (c["p"][0], c["p"][-1])):
            leg[i][e] = q
    tight = []
    for c in corners:
        if not c["r"]:
            continue
        P_, w = c["p"], c["w"]
        pieces = list(zip(P_, P_[1:]))
        hit = any(min([rect_dist(a, x0, y0, x1, y1), rect_dist(b, x0, y0, x1, y1)] + [seg_dist(q, a, b) for q in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))])
                  < w / 2 + CLR - 1e-4 for a, b in pieces for x0, y0, x1, y1 in c["pads"])
        hit = hit or any(seg_dist(s, a, b) < w / 2 + VIA_D / 2 + LINK_TRACK_GAP - 1e-4 for a, b in pieces for s in c["vias"])
        hit = hit or any(seg_seg(a, b, leg[i][1], leg[i][2]) < w / 2 + leg[i][3] / 2 + CLR - 1e-4 for i in c["trk"] for a, b in pieces)
        if hit:
            tight.append(c)
        for d in c["near"]:
            if len(d["p"]) > 1 and any(seg_seg(a, b, e, f) < w / 2 + d["w"] / 2 + CLR - 1e-4 for a, b in pieces for e, f in zip(d["p"], d["p"][1:])):
                tight += [q for q in (c, d) if q["r"] > 0.99 * max(c["r"], d["r"])]
    if os.environ.get("CORNER_DEBUG"):
        for c in tight: print("tight %s %.1f,%.1f r %.2f" % (c["net"], c["pc"][0], c["pc"][1], c["r"]))
    if not tight:
        break
    for c in {id(c): c for c in tight}.values():
        c["r"] *= 0.8
tracks = leg
rounded = kept = 0
for c in corners:
    if c["r"]:
        rounded += 1
        arcs.append((c["net"], c["p"][0], c["p"][len(c["p"]) // 2], c["p"][-1], c["w"]))
        arc_poly.append((c["net"], c["w"], c["p"]))
    else:
        kept += 1
        if os.environ.get("CORNER_DEBUG"):
            print("sharp %s %.1f,%.1f from r %.2f" % (c["net"], c["pc"][0], c["pc"][1], c["r0"]))
print("tracks: zero-length and repeated ones are dropped when written")
print("corners: %d rounded (up to %.1f mm radius), %d too short to round (nearly all inside pads)" % (rounded, CORNER_R, kept))
tracks = [tuple(t) for t in tracks]

# ------------------------------------------------------------------ write tracks
# No zero-length track and no track written twice. Rev B's first copper file had five zero-length draws (a
# route line that starts on a pad and names that pad's centre again) and Bantam Tools 1.2.3 crashed loading
# it; rev A's and M4's files, which load, have none (15 December 2026).
written, dropped = set(), 0
for name, a, b, w, layer in tracks:
    key = (name, layer) + tuple(sorted(((round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4)))))
    if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-4 or key in written:
        dropped += 1
        continue
    written.add(key)
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P(*a)); t.SetEnd(P(*b))
    t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.F_Cu if layer else pcbnew.B_Cu); t.SetNet(netitem(name))
    board.Add(t)
# A rounded corner is written as a chain of short straight tracks, not as a PCB_ARC. Bantam Tools 1.2.3
# crashes (assert in CutManager::cut_arc) when it loads this board's copper with Gerber arcs in it, and loads
# the same routing without them (Zeke, 11 December 2026). CORNER_ARCS=1 writes true arcs again.
CORNER_ARCS = os.environ.get("CORNER_ARCS", "0") == "1"
for (name, p1, pm, p2, w), (_, _, pts) in zip(arcs, arc_poly):
    if CORNER_ARCS:
        t = pcbnew.PCB_ARC(board)
        t.SetStart(P(*p1)); t.SetMid(P(*pm)); t.SetEnd(P(*p2))
        t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(netitem(name))
        board.Add(t)
        continue
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b))
        t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(netitem(name))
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
for ref, d in LABEL_SIDE.items():           # pin names on the plain side, beside each connector, from placement.py
    for pad in pads_of(fps[ref]):
        px, py = pad_xy(pad)
        lab = SHORT.get(pad.GetNetname(), pad.GetNetname().lstrip("/"))
        if d == "L":
            txt(lab, px - 3.0, py + 0.4, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        else:
            txt(lab, px + 3.0, py + 0.4, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_LEFT)
for s_, x, y, layer in TITLES:
    txt(s_, x, y, layer, 1.0)

pcbnew.SaveBoard(PROJ + "/%s.kicad_pcb" % NAME, board)
# ------------------------------------------------------------------ link pads: clearance check on the finished board
# Every link hole's pad, at its real size, against every track and arc of another net (LINK_TRACK_GAP) and every
# surface-mount pad of any net (LINK_SMD_GAP), copper edge to copper edge. A miss fails the build.
def pad_gap(q, r, pad):
    """Edge-to-edge distance from a circle (centre q, radius r) to a pad's copper outline."""
    try:
        d = KC.pad_outline(pad)
        pts = [(ToMM(d.CPoint(k).x) - OX, ToMM(d.CPoint(k).y) - OY) for k in range(d.PointCount())]
    except Exception:
        bb = pad.GetBoundingBox()
        x0, y0, x1, y1 = ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inside = pad.HitTest(P(*q))
    if inside:
        return -r
    return min(seg_dist(q, pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts))) - r
link_rows = []
bad = 0
for name, xy in vias:
    ends = sum(1 for t in tracks if t[4] and t[0] == name for q in (t[1], t[2]) if math.hypot(q[0] - xy[0], q[1] - xy[1]) < 1e-3)
    r = (VIA2_D if ends > 1 else VIA_D) / 2
    worst_t, worst_s = (99, ""), (99, "")
    for on, a, b, w, layer in tracks:
        if on != name and not layer:
            g = seg_dist(xy, a, b) - w / 2 - r
            worst_t = min(worst_t, (g, on))
    for on, p1, pm, p2, w in arcs:
        if on != name:
            g = min(seg_dist(xy, p1, pm), seg_dist(xy, pm, p2)) - w / 2 - r
            worst_t = min(worst_t, (g, on))
    for ref, fp in fps.items():
        for pad in pads_of(fp):
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                worst_s = min(worst_s, (pad_gap(xy, r, pad), "%s pad %s" % (ref, pad.GetNumber())))
            elif pad.GetNetname() != name and ref not in HOLES:
                worst_t = min(worst_t, (pad_gap(xy, r, pad), "%s pad %s" % (ref, pad.GetNumber())))
    link_rows.append((name, xy, worst_t, worst_s))
    if worst_t[0] < LINK_TRACK_GAP - 1e-3:
        bad += 1
        print("LINK CLEARANCE: %s hole at %.1f,%.1f is %.2f mm from %s (needs %.1f)" % (name, xy[0], xy[1], worst_t[0], worst_t[1], LINK_TRACK_GAP))
    if worst_s[0] < LINK_SMD_GAP - 1e-3:
        bad += 1
        print("LINK CLEARANCE: %s hole at %.1f,%.1f is %.2f mm from %s (needs %.1f)" % (name, xy[0], xy[1], worst_s[0], worst_s[1], LINK_SMD_GAP))
for name, xy, wt, ws in link_rows:
    print("  link hole %-10s %5.1f,%5.1f  nearest other copper %.2f mm (%s), nearest SMD pad %.2f mm (%s)" % (name, xy[0], xy[1], wt[0], wt[1], ws[0], ws[1]))
print("link clearance: %d holes, %d problems" % (len(vias), bad))
if bad:
    raise SystemExit("link clearance check failed")

# ------------------------------------------------------------------ one tree per net
# Each net's copper must be a tree (control/pcb/CLAUDE.md, Layout): no track may join two points its net already
# connects. Track ends inside a pad count as that pad; wire links count as track.
loops = 0
padlist = {}
for ref, fp in fps.items():
    for pad in pads_of(fp):
        padlist.setdefault(pad.GetNetname(), []).append((ref, pad))
for name in nets:
    parent = {}
    def root(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def node(q):
        for ref, pad in padlist.get(name, []):
            if pad.HitTest(P(*q)):
                return (ref, pad.GetNumber())
        return (round(q[0], 2), round(q[1], 2))
    pieces = [(a, b) for n_, a, b, w, layer in tracks if n_ == name] + [(p1, p2) for n_, p1, pm, p2, w in arcs if n_ == name]
    for a, b in pieces:
        na, nb = node(a), node(b)
        if na == nb:
            continue
        ra, rb = root(na), root(nb)
        if ra == rb:
            loops += 1
            print("LOOP: %s track %s to %s closes a loop" % (name, na, nb))
        parent[ra] = rb
# ------------------------------------------------------------------ isolation check on the finished copper
iso = 0
pieces = [(n_, a, b, w) for n_, a, b, w, layer in tracks] + [(n_, p1, p2, w) for n_, p1, pm, p2, w in arcs]
for n_, a, b, w in pieces:
    k_ = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05))
    if not all(in_zone(n_, a[0] + (b[0] - a[0]) * i / k_, a[1] + (b[1] - a[1]) * i / k_, w / 2) for i in range(k_ + 1)):
        iso += 1; print("ISOLATION: %s track %s to %s leaves its side" % (n_, a, b))
for ref, fp in fps.items():
    for pad in pads_of(fp):
        if ref in BRIDGE or ref in HOLES or not pad.GetNetname():
            continue
        bb = pad.GetBoundingBox()
        for x_ in (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetRight()) - OX):
            if not in_zone(pad.GetNetname(), x_, pad_xy(pad)[1]):
                iso += 1; print("ISOLATION: %s pad %s is in the gap or over it" % (ref, pad.GetNumber()))
print("isolation: %d battery-side nets, %.1f mm gap, %d problems" % (len(battery), GAP, iso))
if iso:
    raise SystemExit("isolation check failed")
print("one tree per net: %d loops" % loops)
if loops:
    raise SystemExit("a net's copper has a loop")

print("footprints:", len(fps), "track segments:", len(tracks), "link holes:", len(vias), "of which shared by two links:", shared)
if unrouted:
    raise SystemExit("%d connections are not routed: tools/routes.txt does not fit this placement" % unrouted)
