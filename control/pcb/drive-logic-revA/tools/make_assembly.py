#!/usr/bin/env python3
"""Placement diagrams for populating the board: docs/populate-top.svg and docs/populate-bottom.svg.

Each side shows only the parts soldered from that side, with reference and value written on the part,
pin 1 / cathode / + pads filled, and the copper drawn faint. The bottom is drawn as seen from the copper
side, so it is mirrored left to right relative to the top.
"""
import math
import sys
from collections import OrderedDict

import pcbnew

MM = 1e6
HAND_CUT = set()          # links that are hand-cut insulated wire; the rest are kit jumpers
TINT = {"R": "#f3dfc1", "C": "#cfe3f5", "D": "#f5cfd0", "U": "#dcdcdc", "Q": "#dcdcdc",
        "J": "#d5ecd0", "JP": "#f3e3c3", "TP": "#ffe08a", "F": "#f5efc0", "PS": "#dcdcdc", "A": "#dcdcdc"}
# label nudges in mm for parts whose text would sit on a neighbour: ref -> (dx, dy)
NUDGE = {}



def bin_value(ref, val):
    """Capacitor values as the parts bins are labelled: 100n -> .1uF, 4.7u -> 4.7uF, 10u 16V -> 10uF 16V."""
    import re
    m = re.fullmatch(r"([0-9.]+)([pnu])F?( .*)?", val)
    if not ref.startswith("C") or not m:
        return val
    num, unit = float(m.group(1)), m.group(2)
    if unit == "n" and num >= 10:
        num, unit = num / 1000, "u"
    txt = ("%g" % num)
    if txt.startswith("0."):
        txt = txt[1:]
    return txt + unit + "F" + (m.group(3) or "")

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


SHAPE_TYPES = {getattr(pcbnew, n) for n in ("PCB_SHAPE_T", "PCB_FP_SHAPE_T") if hasattr(pcbnew, n)}


def prefix(ref):
    return ref.rstrip("0123456789")


def shape_paths(sh):
    """Polylines (lists of mm points) for one footprint graphic."""
    t = sh.GetShape()
    P = lambda v: (v.x / MM, v.y / MM)
    if t == pcbnew.SHAPE_T_SEGMENT:
        return [[P(sh.GetStart()), P(sh.GetEnd())]]
    if t == pcbnew.SHAPE_T_RECT:
        c = [P(v) for v in sh.GetRectCorners()]
        return [c + c[:1]]
    if t == pcbnew.SHAPE_T_CIRCLE:
        cx, cy = P(sh.GetCenter())
        r = sh.GetRadius() / MM
        return [[(cx + r * math.cos(a * math.pi / 24), cy + r * math.sin(a * math.pi / 24)) for a in range(49)]]
    if t == pcbnew.SHAPE_T_ARC:
        cx, cy = P(sh.GetCenter())
        s, m, e = P(sh.GetStart()), P(sh.GetArcMid()), P(sh.GetEnd())
        r = math.hypot(s[0] - cx, s[1] - cy)
        a0 = math.atan2(s[1] - cy, s[0] - cx)
        sweep = (math.atan2(e[1] - cy, e[0] - cx) - a0) % (2 * math.pi)
        if (math.atan2(m[1] - cy, m[0] - cx) - a0) % (2 * math.pi) > sweep:
            sweep -= 2 * math.pi
        return [[(cx + r * math.cos(a0 + sweep * i / 16), cy + r * math.sin(a0 + sweep * i / 16)) for i in range(17)]]
    if t == pcbnew.SHAPE_T_POLY:
        out = []
        ps = sh.GetPolyShape()
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            pts = [P(o.CPoint(j)) for j in range(o.PointCount())]
            out.append(pts + pts[:1])
        return out
    return []


def chain(segs, holes):
    """Join F.Cu segments that meet where there is no link hole: one bent wire, not two links.
    Returns [(points, net)] sorted top to bottom."""
    at_hole = lambda p: any(math.hypot(p[0] - hx, p[1] - hy) < 0.05 for hx, hy in holes)
    same = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.05
    out = [([(s[0], s[1]), (s[2], s[3])], s[5]) for s in segs]
    merged = True
    while merged:
        merged = False
        for i, (a, na) in enumerate(out):
            for j, (c, nc) in enumerate(out):
                if i == j or na != nc:
                    continue
                for aa in (a, a[::-1]):
                    for cc in (c, c[::-1]):
                        if not merged and same(aa[-1], cc[0]) and not at_hole(aa[-1]):
                            out[i] = (aa + cc[1:], na)
                            del out[j]
                            merged = True
                if merged:
                    break
            if merged:
                break
    return sorted(out, key=lambda l: (min(y for _, y in l[0]), min(x for x, _ in l[0])))


def main(pcb, outdir):
    b = pcbnew.LoadBoard(pcb)
    e = b.GetBoardEdgesBoundingBox()
    X0, Y0, W, H = e.GetX() / MM + 0.05, e.GetY() / MM + 0.05, e.GetWidth() / MM - 0.1, e.GetHeight() / MM - 0.1
    fab = {b.GetLayerID("F.Fab"), b.GetLayerID("B.Fab")}
    fcu, bcu = b.GetLayerID("F.Cu"), b.GetLayerID("B.Cu")

    traces, links, holes = [], [], []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            holes.append((t.GetPosition().x / MM - X0, t.GetPosition().y / MM - Y0))
            continue
        seg = (t.GetStart().x / MM - X0, t.GetStart().y / MM - Y0, t.GetEnd().x / MM - X0, t.GetEnd().y / MM - Y0,
               t.GetWidth() / MM, t.GetNetname())
        (links if t.GetLayer() == fcu else traces).append(seg)
    links = chain(links, holes)

    parts = []
    for f in b.GetFootprints():
        ref = f.GetReference()
        g = []
        for it in f.GraphicalItems():
            # KiCad 7 calls a footprint graphic PCB_FP_SHAPE_T; from KiCad 8 it is PCB_SHAPE_T
            if it.GetLayer() in fab and hasattr(it, "GetShape") and it.Type() in SHAPE_TYPES:
                g += [[(x - X0, y - Y0) for x, y in pl] for pl in shape_paths(it)]
        pads = []
        for p in f.Pads():
            bb = p.GetBoundingBox()
            pads.append(dict(n=p.GetNumber(), x=bb.GetX() / MM - X0, y=bb.GetY() / MM - Y0, w=bb.GetWidth() / MM,
                             h=bb.GetHeight() / MM, d=p.GetDrillSize().x / MM,
                             cx=p.GetPosition().x / MM - X0, cy=p.GetPosition().y / MM - Y0,
                             smd=p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD,
                             first=p.GetNumber() in ("1", "VM") or (ref.startswith("J") and p.GetShape() == pcbnew.PAD_SHAPE_RECT
                                                            and p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD)))
        xs = [x for pl in g for x, _ in pl] + [q["x"] for q in pads] + [q["x"] + q["w"] for q in pads]
        ys = [y for pl in g for _, y in pl] + [q["y"] for q in pads] + [q["y"] + q["h"] for q in pads]
        parts.append(dict(ref=ref, val=bin_value(ref, f.GetValue()), fp=str(f.GetFPID().GetLibItemName()), bottom=f.IsFlipped(),
                          g=g, pads=pads, box=(min(xs), min(ys), max(xs), max(ys))))

    # The red pad is the side the part itself marks: pin 1 of an IC or header (dot, notch, square pad), the band
    # of a diode, the flat of an LED, the stripe of an electrolytic. Diodes and LEDs have their marked (-) lead on
    # pad 1; an electrolytic has + on pad 1 and its stripe on pad 2 (Zeke, 12 December 2026).
    for p in parts:
        for q in p["pads"]:
            q["red"] = (not q["first"]) if p["fp"].startswith("CP") else q["first"]

    for side in ("top", "bottom"):
        mir = side == "bottom"
        fx = (lambda x: W - x) if mir else (lambda x: x)
        mine = [p for p in parts if p["bottom"] == mir and prefix(p["ref"]) != "H"]
        o = []
        A = o.append

        # faint copper and pads
        A('<g stroke="#e3e3e3" stroke-linecap="round" fill="none">')
        for x1, y1, x2, y2, w, _ in traces:
            A('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke-width="%.2f"/>' % (fx(x1), y1, fx(x2), y2, w))
        A('</g>')
        for p in parts:
            own = p in mine
            for q in p["pads"]:
                if q["smd"] and not mir:
                    continue
                mark = own and q["red"] and (prefix(p["ref"]) in ("D", "U", "Q", "J") or p["fp"].startswith("CP"))
                x = fx(q["x"]) - (q["w"] if mir else 0)
                A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.4" fill="%s"/>'
                  % (x, q["y"], q["w"], q["h"], "#d0342c" if mark else ("#c4c4c4" if own else "#e3e3e3")))
        for p in parts:      # holes after every pad, so a bridging pad cannot cover one
            for q in p["pads"]:
                if q["d"] and not q["smd"]:
                    A('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff"/>' % (fx(q["cx"]), q["cy"], q["d"] / 2))
        for x, y in holes:
            A('<circle cx="%.2f" cy="%.2f" r="1.0" fill="#e3e3e3"/><circle cx="%.2f" cy="%.2f" r="0.45" fill="#fff"/>'
              % (fx(x), y, fx(x), y))
        for p in parts:
            if prefix(p["ref"]) == "H":
                q = p["pads"][0]
                A('<circle cx="%.2f" cy="%.2f" r="1.6" fill="#fff" stroke="#999" stroke-width="0.2"/>' % (fx(q["cx"]), q["cy"]))

        if mir:      # where the through-hole parts sit, for orientation
            A('<g font-family="Helvetica,Arial,sans-serif" font-size="1.8" text-anchor="middle" fill="#b5b5b5">')
            for p in parts:
                if not p["bottom"] and prefix(p["ref"]) != "H":
                    x1, y1, x2, y2 = p["box"]
                    A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="#cfcfcf" stroke-width="0.15" stroke-dasharray="0.6 0.6"/>'
                      % (fx(x2), y1, x2 - x1, y2 - y1))
                    A('<text x="%.2f" y="%.2f">%s</text>' % (fx((x1 + x2) / 2), (y1 + y2) / 2 + 0.6, p["ref"]))
            A('</g>')

        # parts on this side
        for p in mine:
            x1, y1, x2, y2 = p["box"]
            x1, x2 = sorted((fx(x1), fx(x2)))
            tint = TINT.get(prefix(p["ref"]), "#e8e8e8")
            small = p["fp"].startswith(("R_1206", "C_1206"))
            if small or not p["g"]:
                A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.3" fill="%s" stroke="#333" stroke-width="0.15"/>'
                  % (x1, y1, x2 - x1, y2 - y1, tint))
            else:
                A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" fill-opacity="0.55"/>' % (x1, y1, x2 - x1, y2 - y1, tint))
                for pl in p["g"]:
                    if p["fp"].startswith("CP") and len(pl) < 40:      # keep the can outline, drop the polarity hatching
                        continue
                    A('<polyline points="%s" fill="none" stroke="#333" stroke-width="0.18" stroke-linejoin="round"/>'
                      % " ".join("%.2f,%.2f" % (fx(x), y) for x, y in pl))
                for q in p["pads"]:      # redraw marked pads over the tint
                    if q["red"] and not (q["smd"] and not mir) and (prefix(p["ref"]) in ("D", "U", "Q", "J") or p["fp"].startswith("CP")):
                        x = fx(q["x"]) - (q["w"] if mir else 0)
                        A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.4" fill="#d0342c"/>' % (x, q["y"], q["w"], q["h"]))
                        if q["d"] and not q["smd"]:
                            A('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff"/>' % (fx(q["cx"]), q["cy"], q["d"] / 2))

        # polarity, drawn the way the part itself is marked (Zeke, 12 December 2026, after U1 went on backwards):
        # a dot and a notch at pin 1 of each IC, a band at the - end of each diode, and + / - beside the leads of
        # diodes, the LED and electrolytics
        for p in mine:
            pre = prefix(p["ref"])
            first = [q for q in p["pads"] if q["first"]]
            if not first:
                continue
            q1 = first[0]
            if pre == "U" and "Pololu" not in p["fp"]:
                pts = [pt for pl in p["g"] for pt in pl]
                if pts:
                    bx1, by1 = min(x for x, _ in pts), min(y for _, y in pts)
                    bx2, by2 = max(x for x, _ in pts), max(y for _, y in pts)
                else:
                    bx1, by1, bx2, by2 = p["box"]
                ccx, ccy = (bx1 + bx2) / 2, (by1 + by2) / 2
                if by2 - by1 > bx2 - bx1:        # long axis vertical: pin 1 end is the top or bottom edge
                    ey = by1 if q1["cy"] < ccy else by2
                    nx, ny = ccx, ey
                    dxs = bx1 + 1.0 if q1["cx"] < ccx else bx2 - 1.0
                    dys = ey + (1.0 if ey == by1 else -1.0)
                else:
                    ex = bx1 if q1["cx"] < ccx else bx2
                    nx, ny = ex, ccy
                    dxs = ex + (1.0 if ex == bx1 else -1.0)
                    dys = by1 + 1.0 if q1["cy"] < ccy else by2 - 1.0
                r = 0.7
                X, Y = fx(nx), ny                                   # notch centre, on the body edge
                ix, iy = fx(ccx) - X, ccy - Y                       # towards the body centre
                n = math.hypot(ix, iy) or 1
                ix, iy = ix / n, iy / n
                p1, p2 = (X + iy * r, Y - ix * r), (X - iy * r, Y + ix * r)
                dx_, dy_ = p2[0] - p1[0], p2[1] - p1[1]
                sweep = 1 if (dy_ * ix - dx_ * iy) > 0 else 0       # sweep 1 bulges to (dy, -dx)
                # notch: a half circle cut into the body edge, drawn dark
                A('<path d="M %.2f %.2f A %.2f %.2f 0 0 %d %.2f %.2f Z" fill="#333"/>' % (p1[0], p1[1], r, r, sweep, p2[0], p2[1]))
                A('<circle cx="%.2f" cy="%.2f" r="0.55" fill="#333"/>' % (fx(dxs), dys))
                p["ic"] = dict(body=(bx1, by1, bx2, by2), notch=(nx, ny), dot=(dxs, dys), c=(ccx, ccy), p1=(q1["cx"], q1["cy"]))
            pol = None
            if pre == "D" and p["fp"].startswith("TO-220"):
                pol = "tab"                           # a rectifier in a transistor case: + and - only, no banded body
            elif pre == "D" and not p["fp"].startswith("LED"):
                pol = "diode"
            elif pre == "D":
                pol = "led"
            elif p["fp"].startswith("CP"):
                pol = "cap"
            if not pol or len(p["pads"]) != 2:
                continue
            q2 = [q for q in p["pads"] if q is not q1][0]
            ax, ay = q2["cx"] - q1["cx"], q2["cy"] - q1["cy"]
            Ln = math.hypot(ax, ay) or 1
            ux, uy = ax / Ln, ay / Ln                 # from pad 1 towards pad 2
            minus, plus = (q1, q2) if pol in ("diode", "led", "tab") else (q2, q1)
            if pol == "diode":                        # body and band: DO-35, 4 x 1.9 mm, band at the - end
                mx, my = (q1["cx"] + q2["cx"]) / 2, (q1["cy"] + q2["cy"]) / 2
                hl, hw = 2.0, 0.95
                vx, vy = -uy, ux
                def quad(a, b):
                    c = [(mx + ux * t + vx * w, my + uy * t + vy * w) for t, w in ((a, -hw), (b, -hw), (b, hw), (a, hw))]
                    return " ".join("%.2f,%.2f" % (fx(x), y) for x, y in c)
                A('<polygon points="%s" fill="#f2c9a0" stroke="#333" stroke-width="0.18"/>' % quad(-hl, hl))
                A('<polygon points="%s" fill="#222"/>' % quad(-hl, -hl + 0.8))
                p["lab_shift"] = (ux * 4.2, uy * 4.2)     # label beside the body, towards the + lead, so the band shows
            for q, sgn in ((minus, -1), (plus, 1)):
                d = -1 if q is q1 else 1              # outward, away from the other lead
                off = max(q["w"], q["h"]) / 2 + 1.3
                tx, ty = q["cx"] + d * ux * off, q["cy"] + d * uy * off
                A('<text x="%.2f" y="%.2f" font-family="Helvetica,Arial,sans-serif" font-size="2.4" font-weight="bold" '
                  'text-anchor="middle" fill="%s">%s</text>' % (fx(tx), ty + 0.85, "#d0342c" if sgn > 0 else "#1f5fbf",
                                                               "+" if sgn > 0 else "\u2212"))

        # wire links go on the plain (top) side
        if not mir:
            for pts, net in links:
                A('<polyline points="%s" fill="none" stroke="#7b3fc4" stroke-width="0.6" stroke-linecap="round" stroke-linejoin="round"/>'
                  % " ".join("%.2f,%.2f" % q for q in pts))
                for x, y in (pts[0], pts[-1]):
                    A('<circle cx="%.2f" cy="%.2f" r="0.7" fill="#7b3fc4"/>' % (x, y))

        # labels last so nothing covers them
        # Illustrator ignores paint-order, so the white halo is a separate copy of the text drawn underneath
        mark = len(o)
        for p in mine:
            x1, y1, x2, y2 = p["box"]
            x1, x2 = sorted((fx(x1), fx(x2)))
            bw, bh = x2 - x1, y2 - y1
            vert = bh > bw * 1.3
            L, S = (bh, bw) if vert else (bw, bh)
            ref, val = p["ref"], p["val"]
            n2 = max(len(ref), len(val))
            fs2 = min(2.6, S / 2.7, max(L / (0.6 * n2), 1.3))
            dx, dy = NUDGE.get(ref, p.get("lab_shift", (0, 0)))
            dx = -dx if mir and "lab_shift" in p and ref not in NUDGE else dx
            cx, cy = (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy
            rot = ' transform="rotate(-90 %.2f %.2f)"' % (cx, cy) if vert else ""
            if fs2 >= 1.15:
                A('<g%s font-size="%.2f" stroke-width="%.2f"><text x="%.2f" y="%.2f" font-weight="bold">%s</text><text x="%.2f" y="%.2f">%s</text></g>'
                  % (rot, fs2, fs2 * 0.22, cx, cy - fs2 * 0.18, esc(ref), cx, cy + fs2 * 0.95, esc(val)))
            else:
                fs = min(2.2, S / 1.25, max(L / (0.56 * (len(ref) + len(val) + 1)), 1.15))
                A('<text%s x="%.2f" y="%.2f" font-size="%.2f" stroke-width="%.2f"><tspan font-weight="bold">%s</tspan> %s</text>'
                  % (rot, cx, cy + fs * 0.36, fs, fs * 0.22, esc(ref), esc(val)))
        if not mir:
            for i, (pts, net) in enumerate(links):
                k = (len(pts) - 1) // 2          # label the middle of the middle segment
                A('<text x="%.2f" y="%.2f" font-size="1.7" font-weight="bold" fill="#7b3fc4" stroke-width="0.5">L%d</text>'
                  % ((pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2 + 0.6, i + 1))
        lab = o[mark:]
        del o[mark:]
        A('<g font-family="Helvetica,Arial,sans-serif" text-anchor="middle" fill="#fff" stroke="#fff" stroke-linejoin="round">')
        o.extend(s.replace(' fill="#7b3fc4"', "") for s in lab)
        A('</g>')
        A('<g font-family="Helvetica,Arial,sans-serif" text-anchor="middle" fill="#111" stroke="none">')
        o.extend(lab)
        A('</g>')

        # legend: parts grouped by value, then the links
        groups = OrderedDict()
        order = ["R", "JP", "C", "D", "F", "Q", "U", "J", "TP", "PS", "A", "H"]
        for p in sorted(mine, key=lambda p: (order.index(prefix(p["ref"])), p["val"], int(p["ref"].lstrip("ACDFHJPQRSTU") or 0))):
            groups.setdefault((prefix(p["ref"]), p["val"], p["fp"].replace("_Milled", "")), []).append(p["ref"])
        rows = []
        for (_, v, fp), r in groups.items():          # four references to a line
            for k in range(0, len(r), 4):
                rows.append((v if k == 0 else "", " ".join(r[k:k + 4]), fp if k == 0 else ""))
        lrows = []
        if not mir:
            for i, (pts, net) in enumerate(links):
                d = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
                how = "hand-cut insulated wire" if net in HAND_CUT else "kit jumper, %d x 0.1 in" % round(d / 2.54)
                lrows.append(("L%d" % (i + 1), "%s  %.1f mm" % (net.lstrip("/"), d), how))
        LX = W + 6
        ly = 2.0
        A('<g font-family="Helvetica,Arial,sans-serif" font-size="2.1" fill="#111">')
        A('<text x="%.1f" y="%.1f" font-weight="bold" font-size="2.4">Parts on this side</text>' % (LX, ly))
        for v, r, fp in rows:
            ly += 3.3
            A('<text x="%.1f" y="%.1f" font-weight="bold">%s</text><text x="%.1f" y="%.1f">%s</text><text x="%.1f" y="%.1f" fill="#777" font-size="1.6">%s</text>'
              % (LX, ly, esc(v), LX + 34, ly, esc(r), LX + 60, ly, esc(fp[:22])))
        if lrows:
            ly += 6
            A('<text x="%.1f" y="%.1f" font-weight="bold" font-size="2.4">Wire links (purple), fit these first</text>' % (LX, ly))
            for a, c, d in lrows:
                ly += 3.3
                A('<text x="%.1f" y="%.1f" font-weight="bold" fill="#7b3fc4">%s</text><text x="%.1f" y="%.1f">%s</text><text x="%.1f" y="%.1f" fill="#777" font-size="1.6">%s</text>'
                  % (LX, ly, a, LX + 8, ly, esc(c), LX + 40, ly, d))
        ly += 6
        A('<rect x="%.1f" y="%.1f" width="2.6" height="2.2" rx="0.4" fill="#d0342c"/><text x="%.1f" y="%.1f" font-weight="bold">Red pad: the side the part marks</text>'
          % (LX, ly - 1.8, LX + 4, ly))
        bullets = []
        if any(prefix(p["ref"]) == "U" and "Pololu" not in p["fp"] for p in mine):
            bullets.append("pin 1 of ICs (dot / notch)")
        if any(prefix(p["ref"]) in ("J",) for p in mine):
            bullets.append("pin 1 of headers")
        if any("Pololu" in p["fp"] for p in mine):
            bullets.append("the driver: its VM pin")
        ds = [p["ref"] for p in mine if prefix(p["ref"]) == "D" and not p["fp"].startswith(("LED", "TO-220"))]
        if ds:
            bullets.append("\u2212 of %s (diode: banded end)" % ", ".join(ds))
        ts = [p["ref"] for p in mine if p["fp"].startswith("TO-220") and prefix(p["ref"]) == "D"]
        if ts:
            bullets.append("\u2212 of %s (TO-220: pin 1, cathode; the tab is the same net)" % ", ".join(ts))
        ls = [p["ref"] for p in mine if p["fp"].startswith("LED")]
        if ls:
            bullets.append("\u2212 of %s (LED: flat, short lead)" % ", ".join(ls))
        cs = [p["ref"] for p in mine if p["fp"].startswith("CP")]
        if cs:
            bullets.append("\u2212 of %s (capacitor: striped side)" % ", ".join(cs))
        for t in bullets:
            ly += 3.0
            A('<text x="%.1f" y="%.1f">\u2022 %s</text>' % (LX + 5, ly, esc(t)))
        for p in [p for p in mine if "ic" in p and 8 <= len(p["pads"]) <= 16]:      # (a SOT-23 fits one way, the Teensy has its USB socket)
            # each IC drawn large, as it looks from this side
            ic = p["ic"]
            k = 2.6
            pads = p["pads"]
            xs = [fx(q["cx"]) for q in pads] + [fx(ic["body"][0]), fx(ic["body"][2])]
            ys = [q["cy"] for q in pads] + [ic["body"][1], ic["body"][3]]
            ox, oy = LX + 8 - min(xs) * k, ly + 9 - min(ys) * k
            T = lambda x, y: (fx(x) * k + ox, y * k + oy)
            for q in pads:
                X, Y = T(q["cx"], q["cy"])
                w, h = q["w"] * k, q["h"] * k
                A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.4" fill="%s"/>'
                  % (X - w / 2, Y - h / 2, w, h, "#d0342c" if q["first"] else "#c4c4c4"))
            b1, b2 = T(ic["body"][0], ic["body"][1]), T(ic["body"][2], ic["body"][3])
            bx, by = min(b1[0], b2[0]), min(b1[1], b2[1])
            bw, bh = abs(b2[0] - b1[0]), abs(b2[1] - b1[1])
            A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.5" fill="#3a3a3a"/>' % (bx, by, bw, bh))
            NX, NY = T(*ic["notch"])
            A('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff"/>' % (NX, NY, 0.8 * k))
            DX, DY = T(*ic["dot"])
            A('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff"/>' % (DX, DY, 0.45 * k))
            # marking: reads with pin 1 at its lower left, so show which way up the printing will be
            CX, CY = T(*ic["c"])
            PX, PY = T(*ic["p1"])
            sx, sy = (1 if PX > CX else -1), (1 if PY > CY else -1)
            horiz = bw >= bh
            for th in ((0, 180) if horiz else (90, 270)):
                c, s_ = round(math.cos(math.radians(th))), round(math.sin(math.radians(th)))
                if (-c - s_ == sx) and (-s_ + c == sy):
                    break
            A('<text x="%.2f" y="%.2f" transform="rotate(%d %.2f %.2f)" font-size="%.1f" font-weight="bold" fill="#fff" '
              'text-anchor="middle">%s</text>' % (CX, CY + 0.9, th, CX, CY, min(2.6, (max(bw, bh) - 3.5) / (0.62 * len(p["val"]))), esc(p["val"])))
            n = len(pads)
            for q in pads:
                if q["n"] in ("1", str(n // 2), str(n // 2 + 1), str(n)):
                    X, Y = T(q["cx"], q["cy"])
                    up = q["cy"] < ic["c"][1] if horiz else None
                    if horiz:
                        tx, ty = X, (Y - q["h"] * k / 2 - 0.8) if up else (Y + q["h"] * k / 2 + 2.2)
                    else:
                        tx, ty = (X - q["w"] * k / 2 - 1.5) if X < CX else (X + q["w"] * k / 2 + 1.5), Y + 0.7
                    A('<text x="%.2f" y="%.2f" font-size="1.9" text-anchor="middle" fill="#555">%s</text>' % (tx, ty, q["n"]))
            ly = max(ys) * k + oy + 8
            A('<text x="%.1f" y="%.1f"><tspan font-weight="bold">%s</tspan> as it looks from this side: dot and notch at pin 1 (red),</text>'
              % (LX + 4, ly, p["ref"]))
            ly += 3.0
            A('<text x="%.1f" y="%.1f">so the printing on it reads <tspan font-weight="bold">%s</tspan>.</text>'
              % (LX + 4, ly, {0: "the right way up", 180: "upside down", 90: "top to bottom", 270: "bottom to top"}[th]))
        if any(prefix(p["ref"]) == "D" or p["fp"].startswith("CP") for p in mine):
            ly += 4.0
            A('<text x="%.1f" y="%.1f"><tspan font-weight="bold" fill="#d0342c">+</tspan> / <tspan font-weight="bold" fill="#1f5fbf">\u2212</tspan> are written beside each polarised part\'s leads.</text>'
              % (LX + 4, ly))
        A('</g>')

        title = ("Logic board rev A, top (plain side): through-hole parts and test pins" if not mir else
                 "Logic board rev A, bottom (copper side): surface-mount parts, drawn as you see it with the copper facing you")
        TW, TH = W + 6 + 84, max(H, ly + 2) + 9
        svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3 -8 %.1f %.1f" width="%d" height="%d">' % (TW + 6, TH + 4, (TW + 6) * 9, (TH + 4) * 9),
               '<rect x="-3" y="-8" width="%.1f" height="%.1f" fill="#fff"/>' % (TW + 6, TH + 4),
               '<text x="0" y="-3" font-family="Helvetica,Arial,sans-serif" font-size="3" font-weight="bold" fill="#111">%s</text>' % title,
               '<rect x="0" y="0" width="%.2f" height="%.2f" fill="#fcfcfa" stroke="#333" stroke-width="0.3"/>' % (W, H)] + o + ['</svg>']
        with open("%s/populate-%s.svg" % (outdir, side), "w") as fh:
            fh.write("\n".join(svg) + "\n")
        print("populate-%s.svg: %d parts%s" % (side, len(mine), ", %d links" % len(links) if not mir else ""))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
