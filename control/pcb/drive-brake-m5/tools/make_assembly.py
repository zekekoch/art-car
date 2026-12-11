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
        "J": "#d5ecd0", "JP": "#d5ecd0", "F": "#f5efc0", "PS": "#dcdcdc", "A": "#dcdcdc"}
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
                mark = own and q["first"] and (prefix(p["ref"]) in ("D", "U", "Q", "J", "JP") or p["fp"].startswith("CP"))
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
                    if q["first"] and not (q["smd"] and not mir) and (prefix(p["ref"]) in ("D", "U", "Q", "J", "JP") or p["fp"].startswith("CP")):
                        x = fx(q["x"]) - (q["w"] if mir else 0)
                        A('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.4" fill="#d0342c"/>' % (x, q["y"], q["w"], q["h"]))
                        if q["d"] and not q["smd"]:
                            A('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff"/>' % (fx(q["cx"]), q["cy"], q["d"] / 2))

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
            dx, dy = NUDGE.get(ref, (0, 0))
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
        order = ["R", "C", "D", "F", "Q", "U", "JP", "J", "PS", "A", "H"]
        for p in sorted(mine, key=lambda p: (order.index(prefix(p["ref"])), p["val"], int(p["ref"].lstrip("ACDFHJPQRSU") or 0))):
            groups.setdefault((prefix(p["ref"]), p["val"], p["fp"].replace("_Milled", "")), []).append(p["ref"])
        rows = [("%s" % v, " ".join(r), fp) for (_, v, fp), r in groups.items()]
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
              % (LX, ly, esc(v), LX + 34, ly, esc(r), LX + 54, ly, esc(fp[:26])))
        if lrows:
            ly += 6
            A('<text x="%.1f" y="%.1f" font-weight="bold" font-size="2.4">Wire links (purple), fit these first</text>' % (LX, ly))
            for a, c, d in lrows:
                ly += 3.3
                A('<text x="%.1f" y="%.1f" font-weight="bold" fill="#7b3fc4">%s</text><text x="%.1f" y="%.1f">%s</text><text x="%.1f" y="%.1f" fill="#777" font-size="1.6">%s</text>'
                  % (LX, ly, a, LX + 8, ly, esc(c), LX + 40, ly, d))
        ly += 6
        A('<rect x="%.1f" y="%.1f" width="2.6" height="2.2" rx="0.4" fill="#d0342c"/><text x="%.1f" y="%.1f">pin 1 of each header; on the driver its VM pin; on diodes the cathode (band); on %s the + lead</text>'
          % (LX, ly - 1.8, LX + 4, ly, " ".join(p["ref"] for p in parts if p["fp"].startswith("CP")) or "electrolytics"))
        leds = [p["ref"] for p in mine if p["fp"].startswith("LED")]
        if leds:
            ly += 3.3
            A('<text x="%.1f" y="%.1f"><tspan font-weight="bold">%s (LED):</tspan> the short lead, by the flat on the rim, is the cathode.</text>'
              % (LX + 4, ly, " ".join(leds)))
            ly += 3.0
            A('<text x="%.1f" y="%.1f">It goes in the red pad, the long lead in the other.</text>' % (LX + 4, ly))
        A('</g>')

        title = ("M5 Brake, top (plain side): through-hole parts and wire links" if not mir else
                 "M5 Brake, bottom (copper side): surface-mount parts, drawn as you see it with the copper facing you")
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
