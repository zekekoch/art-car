#!/usr/bin/env python3
"""List the gaps Bantam's 1/32" end mill is likely to cut alone, where it can leave a hairline bridge.

    check_gaps.py [--strict] <board.kicad_pcb> [report.txt]

Bantam cuts with the 1/32" end mill (0.794 mm) wherever it fits and the 1/64" only where
it does not. On M4 rev A the 1/32" left a sliver of copper between R10's pad and the track
beside it, a gap of 0.93 to 1.02 mm in open board; with "Use detail tool everywhere"
ticked the sliver left Bantam's preview (docs/bench.md, 4 December 2026). Places that were
clean had a gap too narrow for the 1/32" close by, so the 1/64" cut there anyway.

So this lists every gap between a pad and another net's track that is
  - WIDE_ENOUGH to WIDEST mm, wide enough for the 1/32" and narrow enough to matter, and
  - more than ALONE mm from any pad gap under NARROW.

The fix is in the layout (Zeke, 4 December 2026): move the track so the gap is CLEAR mm or
more. "Use detail tool everywhere" is not the answer: it takes M4's traces from 7 min 35 s
to 11 min and wears the 1/64" end mill. CLEAR is a first figure, not a tested one: after
re-routing, look at each place in Bantam's preview for a wing on the pad pointing at a
bump on the track.

The rule comes from one bridge and six inspected places; expect it to need tuning. It
reports and exits 0. --strict exits 1 when anything is listed; a new board's build uses it.

The gaps are measured here, from the pads and tracks in the board file, so the answer does
not depend on the KiCad version and no KiCad is needed. Until 29 December 2026 they were
read out of a KiCad DRC report, which left gaps out: on the Outputs board it missed two
real ones and listed seven pads that have a narrower gap beside them.
Positions are mm from the board's top-left corner, as in the board READMEs.
"""
import math
import os
import re
import sys

WIDE_ENOUGH = 0.794     # mm, the 1/32" end mill: it fits any gap this wide
WIDEST = 1.10           # mm, above this no sliver has been seen
NARROW = 0.77           # mm, a gap under this brings the 1/64" in. Not WIDE_ENOUGH itself: the bridge beside R10 on M4
                        # had a gap of 0.78 mm next to it, and that did not help
ALONE = 3.0             # mm to the nearest pad gap the 1/32" cannot enter
CLEAR = 1.3             # mm, what a listed gap is opened to


def origin(text):
    """Top-left corner of the outline, from the Edge.Cuts lines."""
    xs, ys = [], []
    for block in re.findall(r"\(gr_(?:line|rect)\b.*?\(layer \"Edge\.Cuts\"\)", text, re.S):
        for x, y in re.findall(r"\((?:start|end) ([-\d.]+) ([-\d.]+)\)", block):
            xs.append(float(x))
            ys.append(float(y))
    return (min(xs), min(ys)) if xs else (0.0, 0.0)


def parse(text):
    """The S-expressions of a KiCad file as nested lists of strings."""
    stack = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if m.group(2) == "(":
            stack.append([])
        elif m.group(2) == ")":
            e = stack.pop()
            stack[-1].append(e)
        else:
            stack[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return stack[0][0]


def kids(e, name):
    return [k for k in e if isinstance(k, list) and k and k[0] == name]


def nums(e, name):
    k = kids(e, name)
    return [float(v) for v in k[0][1:] if re.fullmatch(r"-?[\d.]+", v)] if k else []


def turn(x, y, deg):
    """KiCad's rotation: counter-clockwise on the screen, with y pointing down."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


def pad_shape(kind, w, h, ratio):
    """(corner points, radius) in the pad's own frame: every pad is a box, a line or a point grown by a radius."""
    r = {"rect": 0.0, "roundrect": ratio * min(w, h), "oval": min(w, h) / 2, "circle": w / 2}[kind]
    x, y = w / 2 - r, (w if kind == "circle" else h) / 2 - r
    return [(-x, -y), (x, -y), (x, y), (-x, y)], r


def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0.0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def seg_seg(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def inside(p, poly):
    if len(poly) < 3:
        return False
    s = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1])]
    return all(v > 0 for v in s) or all(v < 0 for v in s)


def gap(a, b):
    """Copper edge to copper edge between two items, each (net, points, radius, box, name, at, is_pad)."""
    P, Q = a[1], b[1]
    if inside(P[0], Q) or inside(Q[0], P):
        return 0.0
    d = min(seg_seg(P[i], P[(i + 1) % len(P)], Q[j], Q[(j + 1) % len(Q)]) for i in range(len(P)) for j in range(len(Q)))
    return max(0.0, d - a[2] - b[2])


def arc_points(s, m, e):
    """A track arc through three points, as short straight pieces."""
    D = 2 * (s[0] * (m[1] - e[1]) + m[0] * (e[1] - s[1]) + e[0] * (s[1] - m[1]))
    if abs(D) < 1e-9:
        return [s, e]
    q = [p[0] ** 2 + p[1] ** 2 for p in (s, m, e)]
    c = ((q[0] * (m[1] - e[1]) + q[1] * (e[1] - s[1]) + q[2] * (s[1] - m[1])) / D,
         (q[0] * (e[0] - m[0]) + q[1] * (s[0] - e[0]) + q[2] * (m[0] - s[0])) / D)
    r = math.dist(c, s)
    a0, am, a1 = [math.atan2(p[1] - c[1], p[0] - c[0]) for p in (s, m, e)]
    ccw = (a1 - a0) % (2 * math.pi)
    sweep = ccw if (am - a0) % (2 * math.pi) <= ccw else ccw - 2 * math.pi
    n = max(2, int(abs(sweep) * r / 0.1) + 1)
    return [(c[0] + r * math.cos(a0 + sweep * k / n), c[1] + r * math.sin(a0 + sweep * k / n)) for k in range(n + 1)]


def items(board):
    """Every pad and track piece on the milled (bottom) copper."""
    with open(board) as f:
        text = f.read()
    ox, oy = origin(text)
    t = parse(text)
    names = {n[1]: n[2] for n in kids(t, "net") if len(n) > 2}
    def net_of(e):
        k = kids(e, "net")
        return (k[0][2] if len(k[0]) > 2 else names.get(k[0][1], k[0][1])) if k else ""
    out = []
    def add(net, pts, r, name, at, is_pad):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append((net, pts, r, (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r), name, at, is_pad))
    for fp in kids(t, "footprint"):
        fx, fy, fa = (nums(fp, "at") + [0.0])[:3]
        ref = next((p[2] for p in kids(fp, "property") if p[1] == "Reference"),
                   next((p[2] for p in kids(fp, "fp_text") if p[1] == "reference"), "?"))
        for p in kids(fp, "pad"):
            if p[2] == "np_thru_hole" or not any(v in ("B.Cu", "*.Cu") for v in kids(p, "layers")[0][1:]):
                continue
            px, py, pa = (nums(p, "at") + [0.0])[:3]
            dx, dy = turn(px, py, fa)
            x, y = fx + dx - ox, fy + dy - oy
            w, h = nums(p, "size")
            pts, r = pad_shape(p[3], w, h, (nums(p, "roundrect_rratio") or [0.25])[0])
            pts = [(x + turn(u, v, pa)[0], y + turn(u, v, pa)[1]) for u, v in pts]
            add(net_of(p), pts, r, f"{ref} pin {p[1]}", (x, y), True)
    for kind in ("segment", "arc"):
        for s in kids(t, kind):
            if kids(s, "layer")[0][1] != "B.Cu":
                continue
            pts = [(q[0] - ox, q[1] - oy) for q in (nums(s, k) for k in ("start", "mid", "end")) if q]
            if len(pts) == 3:
                pts = arc_points(*pts)
            for a, b in zip(pts, pts[1:]):
                add(net_of(s), [a, b], nums(s, "width")[0] / 2, "track", None, False)
    return out


def all_gaps(board):
    """(gap, (name, at, is_pad), (name, at, is_pad)) for every pad and any copper of another net closer than WIDEST."""
    every = items(board)
    pads, tracks = [i for i in every if i[6]], [i for i in every if not i[6]]
    say = lambda i: (f"{i[4]} {i[0].lstrip('/') or '?'}", i[5], i[6])
    out = []
    for n, a in enumerate(pads):
        for b in pads[n + 1:] + tracks:
            if (a[0] == b[0] and a[0]) or max(a[3][0] - b[3][2], b[3][0] - a[3][2], a[3][1] - b[3][3], b[3][1] - a[3][3]) > WIDEST:
                continue
            g = gap(a, b)
            if g <= WIDEST:
                out.append((g, say(a), say(b)))
    return out


def gaps(board):
    """(gap, pad name, track name, pad position, distance to the nearest narrow pad gap), narrowest first."""
    every = all_gaps(board)
    # where the 1/64" end mill has to cut: pads in a gap the 1/32" cannot enter
    narrow = [s[1] for g, a, b in every if g < NARROW for s in (a, b) if s[2] and s[1]]
    found = {}
    for g, a, b in every:
        if not WIDE_ENOUGH <= g <= WIDEST or a[2] == b[2]:      # one pad and one track
            continue
        pad, track = (a, b) if a[2] else (b, a)
        if not pad[1]:
            continue
        near = min((math.hypot(pad[1][0] - p[0], pad[1][1] - p[1]) for p in narrow), default=float("inf"))
        if near <= ALONE:
            continue
        key = (pad[0], track[0])
        if key not in found or g < found[key][0]:
            found[key] = (g, pad[1], near)
    return sorted((g, k[0], k[1], at, near) for k, (g, at, near) in found.items())


def main(argv):
    strict = "--strict" in argv
    argv = [a for a in argv if a != "--strict"]
    if len(argv) < 2:
        sys.exit(__doc__)
    rows = gaps(argv[1])
    out = [f"{os.path.basename(argv[1])}: {len(rows)} pad-to-track gap(s) of {WIDE_ENOUGH:.2f} to {WIDEST:.2f} mm "
           f"that the 1/32\" end mill is likely to cut alone"]
    for g, pad, track, at, near in rows:
        far = "none on the board" if near == float("inf") else f"{near:.1f} mm away"
        out.append(f"  {g:.2f} mm  {pad:<26} {track:<22} at ({at[0]:.0f}, {at[1]:.0f}); nearest narrow gap {far}")
    if rows:
        out.append(f"  Move each track to {CLEAR:.1f} mm or more from the pad (control/pcb/CLAUDE.md, Layout).")
    report = "\n".join(out)
    print(report)
    if len(argv) > 2:
        with open(argv[2], "w") as f:
            f.write(report + "\n")
    return 1 if rows and strict else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
