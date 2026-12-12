#!/usr/bin/env python3
"""How much of a board its parts use, and where the empty margins are.

Run with KiCad's Python (the one with pcbnew, path in docs/bench.md):

    board_fill.py <board.kicad_pcb> [more boards ...]

"Nearest neighbour" is the copper-to-copper distance from a part's pads to the closest
pad of any other part. Parts further than FAR from everything are listed as a note (a
connector at an edge often is). So is any pair
of parts with pads on different nets closer than NEAR, the hand-soldering minimum; pads on
the same net may sit closer, since a bridge between them does no harm.

"Share inside the parts' extent" leaves the empty margins out: it is the parts' area over
the rectangle the parts themselves span, so it shows how spread out the parts are.
Built boards: M1 25 %, M3 rev B 23 %. Below SPREAD the parts are flagged as spread out.

"Parts' share" is the area of each part's pads (their bounding box), mounting holes
left out, as a share of the outline. Built boards for comparison: M1 19 %, M3 rev B 17 %.
Below FLOOR the board is flagged as oversized. This is a warning, not a failure: the rule
(control/pcb/CLAUDE.md, Sizing) is not to waste board, never to add a wire link or make
assembly harder to save space.
"""
import sys

import pcbnew

FLOOR = 15.0    # % below which a board is flagged
TARGET = 25.0   # % the outline is first sized for
SPREAD = 20.0   # % inside the parts' own extent below which the parts are flagged as spread out
NEAR = 1.5      # mm, least pad-to-pad gap between two parts (hand soldering)
FAR = 5.0       # mm, a part whose nearest neighbour is further than this is listed


def measure(path):
    board = pcbnew.LoadBoard(path)
    mm = pcbnew.ToMM
    edge = board.GetBoardEdgesBoundingBox()
    w, h = mm(edge.GetWidth()), mm(edge.GetHeight())
    ox, oy = edge.GetX(), edge.GetY()
    parts = 0.0
    rects = {}
    x0 = y0 = float("inf")
    x1 = y1 = float("-inf")
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("H"):       # mounting holes
            continue
        box = None
        for pad in fp.Pads():
            r = pad.GetBoundingBox()
            rects.setdefault(fp.GetReference(), []).append(
                (mm(r.GetX()), mm(r.GetY()), mm(r.GetRight()), mm(r.GetBottom()), pad.GetNetname()))
            if box is None:
                box = pcbnew.BOX2I(r.GetPosition(), r.GetSize())
            else:
                box.Merge(r)
        if box is None:
            continue
        parts += mm(box.GetWidth()) * mm(box.GetHeight())
        x0, y0 = min(x0, mm(box.GetX() - ox)), min(y0, mm(box.GetY() - oy))
        x1, y1 = max(x1, mm(box.GetRight() - ox)), max(y1, mm(box.GetBottom() - oy))
    return w, h, parts, (x0, y0, w - x1, h - y1), neighbours(rects), tight_pairs(rects)


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def neighbours(rects):
    """ref -> (distance to the nearest other part, that part's ref), pad edge to pad edge."""
    out = {}
    for ref, pads in rects.items():
        best = (float("inf"), None)
        for other, opads in rects.items():
            if other == ref:
                continue
            d = min(gap(a, b) for a in pads for b in opads)
            if d < best[0]:
                best = (d, other)
        out[ref] = best
    return out


def tight_pairs(rects):
    """(gap, ref, ref) for parts whose pads on different nets are closer than NEAR."""
    out = []
    refs = sorted(rects)
    for i, a in enumerate(refs):
        for b in refs[i + 1:]:
            ds = [gap(p, q) for p in rects[a] for q in rects[b] if not (p[4] and p[4] == q[4])]
            if ds and min(ds) < NEAR:
                out.append((min(ds), a, b))
    return sorted(out)


def main(paths):
    flagged = False
    for path in paths:
        w, h, parts, (left, top, right, bottom), near, tight = measure(path)
        share = 100.0 * parts / (w * h)
        name = path.split("/")[-1]
        print(f"{name}: {w:.0f} x {h:.0f} mm, parts {parts:.0f} mm2, parts' share {share:.0f} %")
        print(f"  empty margin: left {left:.1f}, top {top:.1f}, right {right:.1f}, bottom {bottom:.1f} mm")
        print(f"  at {TARGET:.0f} % the parts would need {parts / (TARGET / 100):.0f} mm2")
        inner = 100.0 * parts / ((w - left - right) * (h - top - bottom))
        print(f"  share inside the parts' extent: {inner:.0f} %")
        if inner < SPREAD:
            flagged = True
            print(f"  WARNING: parts spread out (under {SPREAD:.0f} % inside their own extent). Move them closer.")
        gaps = sorted(d for d, _ in near.values())
        print(f"  nearest neighbour: median {gaps[len(gaps) // 2]:.1f} mm, widest {gaps[-1]:.1f} mm")
        far = sorted((d, ref, other) for ref, (d, other) in near.items() if d > FAR)
        if far:
            print(f"  note: further than {FAR:.0f} mm from any other part: "
                  + ", ".join(f"{ref} ({d:.1f} to {other})" for d, ref, other in reversed(far)))
        if tight:
            flagged = True
            print(f"  WARNING: closer than {NEAR} mm: " + ", ".join(f"{a}-{b} ({d:.1f})" for d, a, b in tight))
        if share < FLOOR:
            flagged = True
            print(f"  WARNING: under {FLOOR:.0f} %. Pull the outline in, or say in the README why it stays.")
    return flagged


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
