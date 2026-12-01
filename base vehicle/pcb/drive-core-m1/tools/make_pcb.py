"""Place and route the M1 Core board from the schematic netlist. Run with KiCad's Python (see build.sh).

Copper is on B.Cu only. SMD parts sit on the copper side; through-hole parts go in from the plain side.
Tracks on F.Cu are not copper: each one is a wire link soldered between its two end holes.
Coordinates are mm, top view, origin at the board's top-left corner.
"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from sexpr import parse, find, findall

PROJ = sys.argv[1]
NAME = "drive-core-m1"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
OX, OY = 40.0, 40.0
W, H = 110.0, 92.0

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
TX0, TYB, TYT = 14.0, 55.24, 40.0          # Teensy: pad 1, lower row y, upper row y
def tx(i): return TX0 + 2.54 * i

# through-hole: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    "U1": (TX0, TYB, "R"),
    "J6": (19.62, 8.0, "L"),      # control box: CANL at the left end
    # WAGO 2601 lever blocks: the position is the rear pin of pole 1; the front pins are 5 mm nearer the edge
    "J1": (42.5, 11.0, "L"),      # power in, wire entry at the top edge; pole 4 (12 V) at the left
    "J15": (96.6, 31.5, "U"),     # M5 brake power, wire entry at the right edge; GND (pole 2) above VM
    # J11, J12 and J13 are each two shorter headers: the second half starts 5.3 mm after the first half's last pin
    "J13": (102.0, 39.08, "D"),   # M5 brake signals (4 + 3), right edge, facing the gap between the Teensy's rows
    "J11": (14.0, 80.0, "R"),     # M3 Sevcon (4 + 4); the first half sits straight below the Teensy pins it serves
    "J10": (80.6, 80.0, "R"),     # M2 safety
    "J14": (72.12, 80.0, "R"),    # M3 Sevcon CAN
    "J12": (40.57, 80.0, "R"),    # M4 steering (5 + 5)
    "J8": (104.0, 76.0, "D"),      # lights link
    "D4": (8.0, 36.0, "U"),
    "F1": (8.0, 22.0, "U"),
    "JP1": (25.0, 17.0, "U"),
    "D1": (57.0, 9.0, "L"),
    "D2": (54.0, 18.0, "L"),
    "C1": (63.0, 13.5, "R"),
    "U2": (62.0, 26.0, "R"),
    "U3": (93.08, 64.0, "L"),
    "Q1": (96.0, 70.0, "R"),
}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "C8": (16.6, 36.4, "H", "GND"),        # straight above the Teensy GND and 3V3 pins
    "R11": (25.5, 26.0, "H", "/CAN_RS"),
    "R12": (22.5, 20.5, "H", "/CTRL_CANH"),
    "C7": (27.8, 36.2, "H", "GND"),
    "R4": (27.8, 33.6, "H", "GND"),
    "R3": (32.8, 27.6, "H", "/SENSE_12V"),   # straddles the 24 V sense track
    "R10": (31.78, 35.6, "V", "/+3V3"),
    "R9": (34.32, 35.6, "V", "/+3V3"),
    "C6": (38.3, 36.2, "H", "/SENSE_24V"),
    "R2": (38.3, 33.6, "H", "/SENSE_24V"),
    "R1": (34.26, 31.0, "H", "/+24V_IN"),
    "D3": (72.0, 14.0, "V", "/VM"),
    "C2": (76.0, 14.0, "V", "/VM"),
    "C3": (71.0, 32.0, "H", "GND"),
    "C4": (91.8, 67.6, "H", "/+5V"),
    "C5": (97.0, 60.0, "V", "/+3V3_SENS"),
    "R8": (72.42, 35.6, "V", "GND"),
    "R7": (78.0, 36.4, "V", "/NEUTRAL"),      # straddles the 5 V track to J13
    "R6": (72.42, 59.0, "V", "/SAFE_OK_3V3"),
    "R5": (75.6, 60.46, "V", "/SAFE_OK_3V3"),   # the divider ground passes between its pads
    "R13": (93.4, 73.4, "H", "/LIGHTS_TX"),
    "R14": (99.4, 75.4, "H", "/+5V"),
}
U4_AT = (20.5, 30.8)             # SOIC-8, copper side, pins 1-4 toward the Teensy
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
    path = PROJ + "/drive_core.pretty" if lib == "drive_core" else "%s/%s.pretty" % (FPDIR, lib)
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
        if ref == "U1":
            assert pad_xy(padof(fp, "48"))[1] < pad_xy(padof(fp, "1"))[1]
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
    elif ref == "U4":
        for rot in (0, 90, 180, 270):
            setup(rot, True)
            fp.SetPosition(P(*U4_AT))
            p1, p4, p8 = (pad_xy(padof(fp, k)) for k in ("1", "4", "8"))
            if p4[0] < p1[0] - 1 and p1[1] > p8[1] + 1:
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

# ------------------------------------------------------------------ router
G = 0.2                                   # grid, mm
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
CLR, EPS = 0.4, 0.15
WIDTHS = (0.4, 0.8, 1.4)                  # copper track widths in use
WIRE = 0.6                                # drawn width of a wire link on F.Cu
VIA_D, VIA_DRILL = 2.0, 0.9
# A hole where two links meet takes two wires: 1.3 mm fits two 22 or 24 AWG conductors. Its pad grows by 0.3 mm,
# which the router's 0.15 mm margin on the 0.4 mm clearance covers.
VIA2_D, VIA2_DRILL = 2.3, 1.3
# A wire link is one straight preformed breadboard jumper (24 AWG, 0.51 mm, in a 0.9 mm hole), so its two
# holes sit a whole number of 0.1 in apart: the kit has 1 to 10 pitches, then 20, 30, 40 and 50.
LINK_PITCHES = list(range(1, 11)) + [20, 30, 40, 50]
LINK_LENGTHS = [2.54 * k for k in LINK_PITCHES]
BENDY = {"/+5V"}                           # nets whose links are hand-cut insulated wire of any length and shape
EDGE = 0.6
NETW = {"/VM": 1.4, "/+24V_IN": 1.4, "/+12V_IN": 1.4, "GND": 0.8, "/+5V": 0.8}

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

def stamp(m, n, x0, y0, x1, y1):
    """Mark the rectangle (mm) as belonging to net n."""
    ix0, ix1 = max(0, int(math.ceil(x0 / G - 1e-6))), min(NX - 1, int(math.floor(x1 / G + 1e-6)))
    iy0, iy1 = max(0, int(math.ceil(y0 / G - 1e-6))), min(NY - 1, int(math.floor(y1 / G + 1e-6)))
    for iy in range(iy0, iy1 + 1):
        base = iy * NX
        for i in range(base + ix0, base + ix1 + 1):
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
        stamp(m, n, x0 - r, y0 - r, x1 + r, y1 + r)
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
    for pad in fp.Pads():
        x, y = pad_xy(pad)
        bb = pad.GetBoundingBox()
        x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
        tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if ref in HOLES:
            x0, y0, x1, y1 = x - 3.3, y - 3.3, x + 3.3, y + 3.3       # room for an M3 screw head
        add_rect(nid(pad.GetNetname()) if ref not in HOLES else -1, x0, y0, x1, y1, tht)
        padcell.setdefault((ref, pad.GetNumber()), (x, y))      # a WAGO pole has three pads; the first is its rear pin
    # wire links and their holes stay clear of parts
    bb = fp.GetBoundingBox(False)
    x0, y0, x1, y1 = (ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY)
    if ref != "U1":
        for iy in range(max(0, int(math.ceil(y0 / G))), min(NY - 1, int(y1 / G)) + 1):
            for ix in range(max(0, int(math.ceil(x0 / G))), min(NX - 1, int(x1 / G)) + 1):
                novia[iy * NX + ix] = 1
        if not fp.IsFlipped():
            stamp(top, -1, x0, y0, x1, y1)
# no link holes under the Teensy's socket strips or at the board edge
for iy in range(NY):
    for ix in range(NX):
        x, y = ix * G, iy * G
        if x < 2.0 or y < 2.0 or x > W - 2.0 or y > H - 2.0:
            novia[iy * NX + ix] = 1
        if tx(0) - 3 < x < tx(23) + 3 and (abs(y - TYT) < 3.0 or abs(y - TYB) < 3.0):
            novia[iy * NX + ix] = 1

SZ = NX * NY
def cell(xy):
    return int(round(xy[1] / G)) * NX + int(round(xy[0] / G))

nets = {}
for (ref, pin), name in pinnet.items():
    if name.startswith("unconnected-") or ref.startswith("H") or ref not in fps:
        continue
    nets.setdefault(name, []).append((ref, pin))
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
                pl = [tuple(q.split(".")) for q in pads.split() if q != "~"]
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
# tools/route_fences.txt: "net x0 y0 x1 y1" keeps that net's copper out of a rectangle (mm)
fences = {}
for l in open(PROJ + "/tools/route_fences.txt"):
    l = l.split("#")[0].split()
    if l:
        fences.setdefault(l[0], []).append([int(round(float(v) / G)) for v in l[1:5]])

import subprocess, tempfile
work = os.environ.get("ROUTER_WORK") or tempfile.mkdtemp()
exe = os.path.join(work, "router")
subprocess.check_call(["cc", "-O2", "-o", exe, os.path.join(os.path.dirname(os.path.abspath(__file__)), "router.c"), "-lm"])
for k, w in enumerate(WIDTHS):
    bot[w].tofile(open(os.path.join(work, "hard%d.bin" % k), "wb"))
top.tofile(open(os.path.join(work, "hardtop.bin"), "wb"))
array("i", list(novia)).tofile(open(os.path.join(work, "novia.bin"), "wb"))
def write_in(path, entries):
    used = set()
    with open(path, "w") as f:
        f.write("%d %d %g %g %g %g %g %g\n" % (NX, NY, G, CLR, EPS, WIRE, 0.8, VIA_D))
        f.write("0 0.3 1.15 0.2 %g\n" % float(os.environ.get("ROUTER_VIA", "6000")))
        f.write("%d %s\n" % (len(LINK_LENGTHS), " ".join("%g" % v for v in LINK_LENGTHS)))
        f.write("%d %s\n" % (len(WIDTHS), " ".join("%g" % w for w in WIDTHS)))
        f.write("%d\n" % len(entries))
        for name, pl, wps, wov in entries:
            fr = fences.get(name, [])
            if name not in used:
                wps = wps + waypoints.get(name, [])
                used.add(name)
            # with waypoints the copper runs first pad, the points in order, then the other pads
            terms = [cell(padcell[pl[0]])] + [cell(w) for w in wps] + [-1 if q == ("~",) else cell(padcell[q]) for q in pl[1:]]
            f.write("%s %d %d %d %d %d %s %d %s\n" % (name.replace(" ", "_"), nid(name), WIDTHS.index(wov or NETW.get(name, 0.4)), 1 if wps else 0, 1 if name in BENDY else 0, len(terms),
                                                " ".join(str(t) for t in terms), len(fr),
                                                " ".join(" ".join(str(v) for v in r) for r in fr)))
def run_router(tag, entries):
    write_in(os.path.join(work, tag + ".in"), entries)
    r = subprocess.run([exe, work, tag + ".in", tag + ".out"], stderr=subprocess.PIPE, universal_newlines=True)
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
                    if run[0] is not path[0] and path[path.index(run[0]) - 1][0] == 1 and links.get(cur):
                        links[cur][-1][1] = b; links[cur][-1][2] += L
                    else:
                        links.setdefault(cur, []).append([a, b, L])
                tracks.append((cur, xy(run[0][1]), xy(run[-1][1]), wseg, run[0][0]))
            if k < len(path):
                run = [path[k]] if path[k - 1][0] != path[k][0] else [path[k - 1], path[k]]
        else:
            run.append(path[k])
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
fixed |= set((pinnet[q], round(padcell[q][0], 3), round(padcell[q][1], 3)) for q in padcell if q in pinnet)
def in_own_pad(name, q):
    return any(pinnet.get(k) == name and abs(q[0] - v[0]) < 0.3 and abs(q[1] - v[1]) < 0.3 for k, v in padcell.items())
while True:
    keep = [t for t in tracks if math.hypot(t[1][0] - t[2][0], t[1][1] - t[2][1]) > 0.45 or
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
SHORT = {"/+5V": "5V", "/+3V3": "3V3", "/+3V3_B": "3V3", "/+3V3_SENS": "3VS", "/+24V_IN": "24V", "/+12V_IN": "12V", "/+5V_CTRL": "5VC",
         "/CTRL_CANH": "CANH", "/CTRL_CANL": "CANL", "/LIGHTS_TX_P": "TX+", "/LIGHTS_TX_N": "TX-", "/HEARTBEAT": "HB",
         "/SAFE_OK": "SAFE", "/NEUTRAL": "NEUT", "/SEV_CAN_TX": "CTX", "/SEV_CAN_RX": "CRX", "/STEER_POT": "SPOT",
         "/BRAKE_PWM": "PWM", "/BRAKE_DIR": "BDIR", "/BRAKE_FAULT": "FLT", "/BRAKE_CS": "CS", "/BRAKE_POT": "BPOT",
         "/ALARM": "ALM", "/INPOS": "INP"}
for ref in ("J1", "J6", "J8", "J10", "J11", "J12", "J13", "J14", "J15"):
    x, y, d = THT[ref]
    for pad in fps[ref].Pads():
        px, py = pad_xy(pad)
        if (px, py) != padcell[(ref, pad.GetNumber())]:
            continue
        lab = SHORT.get(pad.GetNetname(), pad.GetNetname().lstrip("/"))
        if d in "RL":
            inward = 5.2 if y > H / 2 else -5.2
            txt(lab, px, py - inward if y > H / 2 else py - inward, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_LEFT if y > H / 2 else pcbnew.GR_TEXT_H_ALIGN_RIGHT, 90)
        else:
            txt(lab, px - 5.0, py, pcbnew.F_SilkS, 0.8, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
txt("M1 Core rev A", W / 2, H - 1.6, pcbnew.F_SilkS, 1.0)
txt("COPPER SIDE", W / 2, H - 1.6, pcbnew.B_SilkS, 1.0)

pcbnew.SaveBoard(PROJ + "/%s.kicad_pcb" % NAME, board)
print("footprints:", len(fps), "track segments:", len(tracks), "link holes:", len(vias), "of which shared by two links:", shared)
