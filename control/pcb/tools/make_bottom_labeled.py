#!/usr/bin/env python3
"""Draw a board's copper side as you see it with the board turned over, with everything named, for probing.

    make_bottom_labeled.py board.kicad_pcb out.svg [labels.json] [--top]

Tracks are coloured by net group and named along their length. Every part carries its reference and value,
connector pins are named outside the board edge, chip pins are numbered and listed in a table beside the
board, and wire links (which sit on the part side) are dashed. Shared by every board under control/pcb; each
board's tools/build.sh runs it with KiCad's Python.

labels.json is optional and holds what the board file can't tell:
    "title":  heading
    "groups": [[name in the key, colour, [nets; +5V* is a prefix, *_B a suffix, *FWD* anywhere]], ...]  first match wins
    "names":  {"D1": "loop"}                 written after the reference in place of the value
                                             (a connector is headed "name (J40)" instead)
    "pins":   {"U1": {"1": "VCC", ...}}      what each chip pin does, for the table
    "pin_names": {"J43": {"1": "MISO"}}      a shorter name for a connector pin than its net

--top draws the part side instead, not mirrored, with the copper shown faint as if seen through the board and
the wire links solid. A socketed module's pads then carry the module's own pin names ("Teensy pin 3" in "pins"
is written "3"), and each pin's net is written beside it, so the drawing can be read against the module.
"""
import json
import math
import os
import sys

import pcbnew

MM = 1e6
TOP = "--top" in sys.argv
ARGS = [a for a in sys.argv[1:] if a != "--top"]
PCB, OUT = ARGS[0], ARGS[1]
CFG = json.load(open(ARGS[2])) if len(ARGS) > 2 and os.path.exists(ARGS[2]) else {}
b = pcbnew.LoadBoard(PCB)
def pad_outline(p):
    try:
        return p.GetEffectivePolygon(pcbnew.B_Cu, pcbnew.ERROR_INSIDE).Outline(0)
    except (TypeError, AttributeError):              # KiCad 7 (cloud sessions)
        return p.GetEffectivePolygon().Outline(0)
bb = b.GetBoardEdgesBoundingBox()
OX, OY, W, H = bb.GetLeft() / MM, bb.GetTop() / MM, bb.GetWidth() / MM, bb.GetHeight() / MM

GROUPS = CFG.get("groups") or [["GND", "#4a4a4a", ["GND"]], ["Supplies", "#d6332b", ["+*", "VM"]]]
OTHER = "#3f78c4"
NAMES, PINS = CFG.get("names", {}), CFG.get("pins", {})
# parts with a connector's prefix that are not connectors (a 0 ohm resistor called JP1): drawn as plain parts
PLAIN = set(CFG.get("not_connectors", []))
EDGE_REACH = 14            # a connector this close to an edge has its pins named outside the board


def nm(net):
    return "" if net.startswith("unconnected-") else net.lstrip("/")


def match(pat, name):
    """GND matches exactly; +5V* a prefix; *_FWD a suffix; *FWD* anywhere."""
    if pat.startswith("*") and pat.endswith("*") and len(pat) > 2:
        return pat[1:-1] in name
    if pat.endswith("*"):
        return name.startswith(pat[:-1])
    if pat.startswith("*"):
        return name.endswith(pat[1:])
    return name == pat


def colour(net):
    if not nm(net):
        return "#9a9a9a"
    for _, c, nets in GROUPS:
        if any(match(pat, nm(net)) for pat in nets):
            return c
    return OTHER


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def conn_title(fp):
    """A connector's heading: its friendly name with the reference after it, or the reference and value."""
    ref = fp.GetReference()
    return "%s (%s)" % (NAMES[ref], ref) if ref in NAMES else "%s  %s" % (ref, fp.GetValue())


def is_conn(ref):
    return ref.rstrip("0123456789") in ("J", "JP") and ref not in PLAIN


# ---- what is on the board, in board mm (not yet mirrored) ---------------------------------------
parts = []
for fp in sorted(b.GetFootprints(), key=lambda f: (f.GetReference().rstrip("0123456789"), len(f.GetReference()), f.GetReference())):
    pads = [p for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and p.IsOnLayer(pcbnew.B_Cu)]
    parts.append((fp, pads))


def edge_of(pads):
    """Which board edge a connector sits on: 'L', 'R', 'T', 'B' in the mirrored drawing, or '' if inboard."""
    cx = sum(p.GetPosition().x for p in pads) / len(pads) / MM - OX
    cy = sum(p.GetPosition().y for p in pads) / len(pads) / MM - OY
    if TOP:
        d, side = min((cx, "L"), (W - cx, "R"), (cy, "T"), (H - cy, "B"))
    else:
        d, side = min((W - cx, "L"), (cx, "R"), (cy, "T"), (H - cy, "B"))  # mirrored: board right edge is drawn left
    return side if d <= EDGE_REACH else ""


def pin_name(fp, p):
    return CFG.get("pin_names", {}).get(fp.GetReference(), {}).get(p.GetNumber()) or nm(p.GetNetname()) or "nc"


def pin_text(fp, p):
    return "%s  %s" % (p.GetNumber(), pin_name(fp, p))


def in_rows(pads, side):
    """A connector with two rows of pins has pins behind one another as seen from the edge: group them."""
    rows = {}
    for p in pads:
        q = p.GetPosition()
        rows.setdefault(round((q.y if side in "LR" else q.x) / MM), {})[p.GetNumber()] = p
    return [list(r.values()) for r in rows.values()]


need = {"L": 0, "R": 0, "T": 0, "B": 0}
for fp, pads in parts:
    if is_conn(fp.GetReference()) and pads:
        side = edge_of(pads)
        if side:
            need[side] = max(need[side], max(sum(len(pin_text(fp, p)) + 2 for p in row) - 2 for row in in_rows(pads, side)) * 0.75 + 4)
ML, MR = max(8, need["L"] + 3), max(8, need["R"] + 3)
MT, MB = max(13, need["T"] + 12), max(6, need["B"] + 6)
for fp, pads in parts:                                 # room for connector titles on the left and right
    if is_conn(fp.GetReference()) and pads and edge_of(pads) in ("L", "R"):
        t = len(conn_title(fp)) * 0.87 + 4
        if edge_of(pads) == "L":
            ML = max(ML, t)
        else:
            MR = max(MR, t)


def X(x):                                              # board units -> drawing mm, mirrored unless --top
    return ML + (x / MM - OX) if TOP else ML + W - (x / MM - OX)


def Y(y):
    return MT + (y / MM - OY)


labels, boxes = [], []
HALO = 'paint-order="stroke" stroke="#fff" stroke-width="0.55" stroke-linejoin="round"'


def box(x, y, s, size, anchor="middle", rot=0):
    """Rough bounding box (x0, y0, x1, y1) of a label; y is the text baseline."""
    w, h = len(s) * size * 0.56, size * 0.95
    x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
    pts = [(x0, y - h), (x0 + w, y - h), (x0 + w, y + 0.15 * size), (x0, y + 0.15 * size)]
    a = math.radians(rot)
    pts = [(x + (px - x) * math.cos(a) - (py - y) * math.sin(a), y + (px - x) * math.sin(a) + (py - y) * math.cos(a))
           for px, py in pts]
    return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))


def hits(bx, pad=0.25):
    return sum(1 for o in boxes if bx[0] < o[2] + pad and o[0] < bx[2] + pad and bx[1] < o[3] + pad and o[1] < bx[3] + pad)


def text(x, y, s, size=1.3, anchor="middle", rot=0, fill="#111", weight="bold", halo=True, into=None):
    t = '<text x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s" fill="%s" font-weight="%s" %s%s>%s</text>' % (
        x, y, size, anchor, fill, weight, HALO if halo else "",
        ' transform="rotate(%.1f %.2f %.2f)"' % (rot, x, y) if rot else "", esc(s))
    if into is None:
        boxes.append(box(x, y, s, size, anchor, rot))
        labels.append(t)
    else:
        into.append(t)


def first_clear(cands):
    """cands: (x, y, s, size, anchor, rot). The first that touches no label, else the one touching fewest."""
    best = min(cands, key=lambda c: (hits(box(*c)), cands.index(c)))
    return best


# ---- copper ---------------------------------------------------------------
zones, copper, links, segs, obstacles, pad_pts = [], [], [], [], [], []
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(pcbnew.B_Cu):
        continue
    ps = z.GetFilledPolysList(pcbnew.B_Cu)
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        d = "M" + " L".join("%.3f,%.3f" % (X(o.CPoint(j).x), Y(o.CPoint(j).y)) for j in range(o.PointCount())) + "Z"
        for h in range(ps.HoleCount(i)):
            ho = ps.Hole(i, h)
            d += " M" + " L".join("%.3f,%.3f" % (X(ho.CPoint(j).x), Y(ho.CPoint(j).y)) for j in range(ho.PointCount())) + "Z"
        zones.append('<path d="%s" fill="%s" fill-opacity="0.28" fill-rule="evenodd"/>' % (d, colour(z.GetNetname())))

for t in b.GetTracks():
    net = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        try:
            r = t.GetWidth(pcbnew.B_Cu) / MM / 2
        except TypeError:
            r = t.GetWidth() / MM / 2
        copper.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="%s"/>' % (X(p.x), Y(p.y), r, colour(net)))
        copper.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="#fff"/>' % (X(p.x), Y(p.y), t.GetDrillValue() / MM / 2))
        obstacles.append((X(p.x), Y(p.y), r + 0.2))
        pad_pts.append((X(p.x), Y(p.y), net))
        continue
    s, e = t.GetStart(), t.GetEnd()
    a, c = (X(s.x), Y(s.y)), (X(e.x), Y(e.y))
    if t.GetLayer() == pcbnew.B_Cu:
        copper.insert(0, '<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="%s" stroke-width="%.2f"/>' % (
            *a, *c, colour(net), t.GetWidth() / MM))
        segs.append((math.dist(a, c), a, c, net))
        n = max(1, int(math.dist(a, c) / 1.0))
        for i in range(n + 1):
            obstacles.append((a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n, 0.5))
    else:
        links.append((a, c, net))

pads_svg, bodies, geo = [], [], {}
for fp, pads in parts:
    for p in fp.Pads():
        c = p.GetPosition()
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            pads_svg.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="#fff" stroke="#8a7a5c" stroke-width="0.2"/>' % (
                X(c.x), Y(c.y), p.GetDrillSize().x / MM / 2))
            continue
        if p not in pads and not p.IsOnLayer(pcbnew.B_Cu):
            continue
        o = pad_outline(p)
        pts = [(X(o.CPoint(i).x), Y(o.CPoint(i).y)) for i in range(o.PointCount())]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        geo[(fp.GetReference(), p.GetNumber(), c.x, c.y)] = (min(xs), min(ys), max(xs), max(ys))
        pads_svg.append('<polygon points="%s" fill="%s"/>' % (" ".join("%.3f,%.3f" % q for q in pts), colour(p.GetNetname())))
        if p.GetDrillSize().x:
            pads_svg.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="#fff"/>' % (X(c.x), Y(c.y), p.GetDrillSize().x / MM / 2))
        obstacles.append((X(c.x), Y(c.y), max(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 0.3))
        pad_pts.append((X(c.x), Y(c.y), p.GetNetname()))
    smd = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if smd and len(smd) == len(pads):                 # a part soldered on this side: outline it
        g = [geo[(fp.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)] for p in smd]
        x0, y0, x1, y1 = min(q[0] for q in g), min(q[1] for q in g), max(q[2] for q in g), max(q[3] for q in g)
        bodies.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.3" fill="none" stroke="#333" '
                      'stroke-width="0.14" stroke-dasharray="0.5 0.35"/>' % (x0 - 0.3, y0 - 0.3, x1 - x0 + 0.6, y1 - y0 + 0.6))


def pad_box(fp, p):
    return geo[(fp.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)]


# ---- parts ----------------------------------------------------------------
def clearance(x, y, own):
    """Distance to the nearest pad or hole of another part. Text over a track still reads, over a pad it doesn't,
    so tracks only count for a little."""
    pad = min((math.dist((x, y), (ox, oy)) - r for ox, oy, r in obstacles if r > 0.6 and (ox, oy) not in own), default=99)
    track = min((math.dist((x, y), (ox, oy)) - r for ox, oy, r in obstacles if r <= 0.6), default=99)
    return min(pad, 4) + (0.4 if track > 0.3 else 0)


def beside(s, pp, cx, cy, own, size=1.25):
    """Put a short part's name next to its pads, on the emptiest of the four sides."""
    x0, y0 = min(q[0] for q in pp), min(q[1] for q in pp)
    x1, y1 = max(q[2] for q in pp), max(q[3] for q in pp)
    half = len(s) * size * 0.28
    cands = []
    for gap in (0.9, 1.8):
        cands += [(cx, y0 - gap, 0), (cx, y1 + gap + size * 0.8, 0), (x0 - gap, cy, -90), (x1 + gap + size * 0.8, cy, -90)]
    best = None
    for x, y, rot in cands:
        samples = [(x + k * half, y - size * 0.4) if rot == 0 else (x - size * 0.4, y + k * half) for k in (-1, -0.5, 0, 0.5, 1)]
        score = min(clearance(sx, sy, own) for sx, sy in samples) - 5 * hits(box(x, y, s, size, "middle", rot)) + (0.5 if rot == 0 else 0)
        if best is None or score > best[0] + 0.25:
            best = (score, x, y, rot)
    _, x, y, rot = best
    text(x, y, s, size, rot=rot)


def module_pin(ref, num):
    """--top: the pin's name as printed on a socketed module ("Teensy pin 18/SDA" -> "18"), else the pad number."""
    s = PINS.get(ref, {}).get(num, "")
    if not TOP or not s:
        return num
    return s.split(" pin ")[-1].split("/")[0]


chips = []
for fp, pads in parts:
    ref, val = fp.GetReference(), fp.GetValue()
    if not pads:
        continue
    pp = [(X(p.GetPosition().x), Y(p.GetPosition().y), p) for p in pads]
    pbx = [pad_box(fp, p) for p in pads]
    cx, cy = sum(p[0] for p in pp) / len(pp), sum(p[1] for p in pp) / len(pp)
    own = {(p[0], p[1]) for p in pp}
    label = "%s %s" % (ref, NAMES.get(ref, val))

    if is_conn(ref):
        seen, uniq = set(), []
        side = edge_of(pads)
        key = {"L": lambda q: q[0], "R": lambda q: -q[0], "T": lambda q: q[1], "B": lambda q: -q[1], "": lambda q: 0}[side]
        for q in sorted(pp, key=key):                 # a pin with two legs is named once, at the leg nearest the edge
            if q[2].GetNumber() not in seen:
                seen.add(q[2].GetNumber())
                uniq.append(q)
        title = conn_title(fp)
        if not side:                                  # inboard: names beside the pads
            horiz = max(q[0] for q in uniq) - min(q[0] for q in uniq) >= max(q[1] for q in uniq) - min(q[1] for q in uniq)
            one_row = (max(q[1] for q in uniq) - min(q[1] for q in uniq) < 0.5) if horiz else (max(q[0] for q in uniq) - min(q[0] for q in uniq) < 0.5)
            for x, y, p in uniq:
                col, s = colour(p.GetNetname()), pin_text(fp, p)
                x0, y0, x1, y1 = pad_box(fp, p)
                if horiz and one_row:
                    text(x + 0.45, y1 + 0.6, s, 1.1, anchor="end", rot=-90, fill=col)
                elif x < cx or (abs(x - cx) < 0.3 and clearance(x0 - 3, y, own) > clearance(x1 + 3, y, own)):
                    text(x0 - 0.5, y + 0.4, "%s  %s" % (pin_name(fp, p), p.GetNumber()), 1.1, anchor="end", fill=col)
                else:
                    text(x1 + 0.5, y + 0.4, s, 1.1, anchor="start", fill=col)
            text(*first_clear([(cx, min(q[1] for q in pbx) - 1.0, title, 1.4, "middle", 0),
                               (cx, max(q[3] for q in pbx) + 2.2, title, 1.4, "middle", 0)]))
            continue
        used, longest = {}, 0                         # text already written on each row, for a connector with two rows of pins
        for x, y, p in uniq:
            col, s = colour(p.GetNetname()), pin_text(fp, p)
            row = round(y if side in "LR" else x)
            off = used.get(row, 0)                    # the pin behind is named further out, on the same line
            used[row] = off + len(s) * 0.75 + 1.5
            longest = max(longest, off + len(s) * 0.75)
            if side in "LR":
                ex = ML - 1.5 if side == "L" else ML + W + 1.5
                labels.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.15"/>' % (x, y, ex, y, col))
                text(ex + (-0.6 - off if side == "L" else 0.6 + off), y + 0.45, s, 1.3, anchor="end" if side == "L" else "start", fill=col)
            else:
                ey = MT - 1.5 if side == "T" else MT + H + 1.5
                labels.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.15"/>' % (x, y, x, ey, col))
                text(x + 0.45, ey + (-0.6 - off if side == "T" else 0.6 + off), s, 1.3, anchor="start" if side == "T" else "end", rot=-90, fill=col)
        if side in "LR":
            tx, anchor = (ML - 2.1, "end") if side == "L" else (ML + W + 2.1, "start")
            ys = [q[1] for q in uniq]
            text(*first_clear([(tx, min(ys) - 2.2, title, 1.5, anchor, 0), (tx, max(ys) + 3.4, title, 1.5, anchor, 0)]))
        else:
            far = longest + 3.6
            base = MT - far if side == "T" else MT + H + far + 1.2
            step = -2.4 if side == "T" else 2.4
            text(*first_clear([(cx, base + step * k, title, 1.5, "middle", 0) for k in range(4)]))
        continue

    if len(pads) >= 6:                                # a chip: name in the middle, pins numbered, table at the side
        chips.append((ref, val, pads))
        for (x, y, p), (x0, y0, x1, y1) in zip(pp, pbx):
            tall = (y1 - y0) >= (x1 - x0)
            if p.GetDrillSize().x and max(x1 - x0, y1 - y0) >= 2.3:   # room on the pad beside the hole
                d = (max(x1 - x0, y1 - y0) / 2 - 0.48) * (1 if (cy > y if tall else cx > x) else -1)
                mp = module_pin(ref, p.GetNumber())
                text(x + (0 if tall else d), y + (d if tall else 0) + 0.3, mp, 0.8 if len(mp) < 3 else 0.62, fill="#fff", halo=False)
                if TOP and tall and len(pads) >= 20 and nm(p.GetNetname()):      # a module's pin: its net, written inward
                    if cy > y:
                        text(x + 0.42, y1 + 0.5, nm(p.GetNetname()), 1.05, anchor="end", rot=-90, fill=colour(p.GetNetname()))
                    else:
                        text(x + 0.42, y0 - 0.5, nm(p.GetNetname()), 1.05, anchor="start", rot=-90, fill=colour(p.GetNetname()))
            elif p.GetNumber() == "1" or not p.GetDrillSize().x:      # small pads: number just outside the pad
                out = -1 if (cy > y if tall else cx > x) else 1
                if tall:
                    text(x, (y0 - 0.25) if out < 0 else (y1 + 0.85), p.GetNumber(), 0.75, weight="normal")
                else:
                    text((x0 - 0.2) if out < 0 else (x1 + 0.2), y + 0.27, p.GetNumber(), 0.75, anchor="end" if out < 0 else "start", weight="normal")
        if any(p.GetDrillSize().x for p in pads):
            dxs = (0, -8, 8, -16, 16, -24, 24) if TOP else (0, -8, 8)
            text(*first_clear([(cx + dx, cy + 0.5 + dy, label, 1.5, "middle", 0) for dy in (0, -2.2, 2.2) for dx in dxs]))
        else:
            beside(label, pbx, cx, cy, own, 1.3)
        continue

    span = max(math.dist((a[0], a[1]), (c[0], c[1])) for a in pp for c in pp)
    if len(pp) == 2 and span > 7:                     # a leaded resistor: written between its pads, along the body
        (x1, y1, _), (x2, y2, _) = pp
        ang = 0 if abs(x2 - x1) > abs(y2 - y1) else -90
        for t in (0.5, 0.42, 0.58):
            x, y = x1 + (x2 - x1) * t + (0.45 if ang else 0), y1 + (y2 - y1) * t + (0 if ang else 0.45)
            if not hits(box(x, y, label, 1.25, "middle", ang)):
                break
        text(x, y, label, 1.25, rot=ang)
        continue
    beside(label, pbx, cx, cy, own, 1.25 if any(p.GetDrillSize().x for p in pads) else 1.1)

# ---- track names: along every long segment, at least one per net, clear of the labels already down ------
placed = []


def along(a, c, net, t, size, prefix=""):
    x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
    ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
    ang = ang - 180 if ang > 90 else ang + 180 if ang <= -90 else ang
    n = math.hypot(c[0] - a[0], c[1] - a[1]) or 1
    ux, uy = -(c[1] - a[1]) / n, (c[0] - a[0]) / n            # drop the baseline so the text is centred on the line
    if uy < 0:
        ux, uy = -ux, -uy
    x, y = x + ux * size * 0.34, y + uy * size * 0.34
    return x, y, ang, box(x, y, prefix + nm(net), size, "middle", ang)


def foreign_pads(bx, net):
    return sum(1 for px, py, pnet in pad_pts if pnet != net and bx[0] - 0.9 < px < bx[2] + 0.9 and bx[1] - 0.9 < py < bx[3] + 0.9)


def candidates(a, c, net, offsets):
    """Places for a net's name on one segment: (badness, x, y, angle), best first."""
    n = math.hypot(c[0] - a[0], c[1] - a[1]) or 1
    px, py = -(c[1] - a[1]) / n, (c[0] - a[0]) / n
    out = []
    for off in offsets:                                      # a short net may have to be named beside its track
        for t in (0.5, 0.36, 0.64, 0.25, 0.75, 0.15, 0.85):
            x, y, ang, bx = along(a, c, net, t, 1.2)
            x, y = x + px * off, y + py * off
            bx = (bx[0] + px * off, bx[1] + py * off, bx[2] + px * off, bx[3] + py * off)
            if any(m == net and math.dist((x, y), q) < 16 for m, q in placed):
                continue
            inside = ML < bx[0] and bx[2] < ML + W and MT < bx[1] and bx[3] < MT + H
            out.append((hits(bx) * 10 + foreign_pads(bx, net) + (1 if off else 0) + (0 if inside else 50), x, y, ang))
    return sorted(out)


def put(net, cand):
    _, x, y, ang = cand
    placed.append((net, (x, y)))
    text(x, y, nm(net), 1.2, rot=ang, fill=colour(net))


segs.sort(key=lambda s: -s[0])
for length, a, c, net in segs:
    if nm(net) and length >= len(nm(net)) * 0.7 + 1.5:
        cs = candidates(a, c, net, (0,))
        if cs and cs[0][0] == 0:
            put(net, cs[0])
for net in sorted({s[3] for s in segs if nm(s[3])} - {n for n, _ in placed}):      # nets that found no clear spot
    cs = sorted(k for length, a, c, n in segs if n == net for k in candidates(a, c, net, (0, 1.9, -1.9, 3.0, -3.0))[:3])
    if cs:
        put(net, cs[0])

# ---- wire links (on the other side) ---------------------------------------
link_svg = []
for a, c, net in links:
    link_svg.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="%s" stroke-width="%s" %s '
                    'opacity="0.9"/>' % (*a, *c, colour(net), "0.7" if TOP else "0.45",
                                         'stroke-linecap="round"' if TOP else 'stroke-dasharray="1.1 0.8"'))
for a, c, net in sorted(links, key=lambda l: -math.dist(l[0], l[1])):
    if math.dist(a, c) < 9:
        continue
    for t in (0.5, 0.35, 0.65, 0.2, 0.8):
        x, y, ang, bx = along(a, c, net, t, 1.0, "link ")
        if not hits(bx) and not foreign_pads(bx, net):
            text(x, y, "link " + nm(net), 1.0, rot=ang, fill=colour(net), weight="normal")
            break

# ---- side panel: chip pin tables and the key, in as many columns as it takes ----------------------
rows = []                                        # (kind, payload)
for ref, val, pads in chips:
    rows.append(("head", "%s %s pins" % (ref, val)))
    seen = set()
    for p in sorted(pads, key=lambda p: (len(p.GetNumber()), p.GetNumber())):
        if p.GetNumber() in seen:
            continue
        seen.add(p.GetNumber())
        rows.append(("pin", (module_pin(ref, p.GetNumber()), p.GetNetname(), PINS.get(ref, {}).get(p.GetNumber(), ""))))
    rows.append(("gap", None))
rows.append(("head", "Track colours"))
used = {colour(n) for _, _, _, n in segs} | {colour(n) for _, _, n in pad_pts}
for name, c, _ in GROUPS + [["Other signals", OTHER, []]]:
    if c in used:
        rows.append(("key", (name, c)))
if links:
    rows.append(("link", None))
rows.append(("sq", None))

net_w = max([len(nm(r[1][1])) for r in rows if r[0] == "pin"] + [8]) * 0.78 + 5.5
desc_w = max([len(r[1][2]) for r in rows if r[0] == "pin"] + [0]) * 0.66
col_w = max(net_w + desc_w + 4, 44)
panel, px0 = [], ML + W + MR + 4
px, py, bottom = px0, MT + 1, MT + H + MB - 3
for i, (kind, v) in enumerate(rows):
    block = 3 + sum(1 for r in rows[i + 1:i + 4] if r[0] != "head") * 2.3 if kind == "head" else 2.4
    if py + block > bottom and py > MT + 1:
        px, py = px + col_w, MT + 1
        if kind == "gap":
            continue
    if kind == "head":
        text(px, py, v, 1.6, anchor="start", halo=False, into=panel)
        py += 0.4
    elif kind == "pin":
        text(px + 2.4, py, v[0], 1.3, anchor="end", halo=False, into=panel)
        text(px + 3.6, py, nm(v[1]) or "not connected", 1.3, anchor="start", fill=colour(v[1]), halo=False, into=panel)
        if v[2]:
            text(px + net_w, py, v[2], 1.2, anchor="start", weight="normal", fill="#444", halo=False, into=panel)
    elif kind == "key":
        panel.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.8"/>' % (px, py - 0.45, px + 4, py - 0.45, v[1]))
        text(px + 5.2, py, v[0], 1.3, anchor="start", weight="normal", halo=False, into=panel)
    elif kind == "link":
        panel.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="#555" stroke-width="%s"/>' % (
            px, py - 0.45, px + 4, py - 0.45, "0.7" if TOP else '0.45" stroke-dasharray="1.1 0.8'))
        text(px + 5.2, py, "wire link on this side" if TOP else "wire link on the part side", 1.3, anchor="start", weight="normal", halo=False, into=panel)
    elif kind == "sq":
        panel.append('<rect x="%.2f" y="%.2f" width="1.8" height="1.8" fill="#777"/>' % (px + 1.1, py - 1.4))
        text(px + 5.2, py, "square pad: pin 1, LED cathode", 1.3, anchor="start", weight="normal", halo=False, into=panel)
    py += 2.3 if kind != "gap" else 2.6

TW, TH = px + col_w, MT + H + MB
out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.1f %.1f" width="%.0fmm" height="%.0fmm" '
       'font-family="Helvetica, Arial, sans-serif">' % (TW, TH, TW * 2.2, TH * 2.2),
       '<rect width="100%" height="100%" fill="#fff"/>',
       '<rect x="%g" y="%g" width="%g" height="%g" fill="#f6ecd9" stroke="#8a7a5c" stroke-width="0.25"/>' % (ML, MT, W, H)]
title = CFG.get("title") or os.path.basename(PCB).replace(".kicad_pcb", "")
if TOP:
    text(3, 4.4, title + ": part side, seen from above", 2.2, anchor="start", halo=False, into=out)
    text(3, 7.4, "Tracks are on the far side, drawn faint as if seen through the board. Dashed outlines are parts soldered on the copper side.",
         1.3, anchor="start", weight="normal", fill="#444", halo=False, into=out)
else:
    text(3, 4.4, title + ": copper side, seen from below", 2.2, anchor="start", halo=False, into=out)
    text(3, 7.4, "Mirrored left to right from the part side. Dashed outlines are parts soldered on this side.",
         1.3, anchor="start", weight="normal", fill="#444", halo=False, into=out)
for fp, pads in parts:                                # mounting holes with no pad at all
    if not list(fp.Pads()):
        p = fp.GetPosition()
        out.append('<circle cx="%.2f" cy="%.2f" r="1.6" fill="#fff" stroke="#8a7a5c" stroke-width="0.2"/>' % (X(p.x), Y(p.y)))
if TOP:                                              # copper faint; pads stay solid, since their holes come through
    zones, copper = ['<g opacity="0.45">'] + zones, copper + ["</g>"]
out += zones + copper + pads_svg + bodies + link_svg + labels + panel + ["</svg>"]
open(OUT, "w").write("\n".join(out))
print("%s: %d track names, %d link segments, %d chip tables" % (os.path.basename(OUT), len(placed), len(links), len(chips)))
