#!/usr/bin/env python3
"""Laser-cut plywood plate that holds the four drive boards as one unit.

Reads each board's outline (Edge.Cuts) and mounting holes (MountingHole
footprints) from its .kicad_pcb, so the plate follows the boards if they
change. Writes control/pcb/drive-board-plate.svg, in mm.

Layout (Zeke, 5 December 2026): M1 Core on the right; on the left, top to
bottom, the boards in the order of M1's bottom-edge connectors read left to
right: M3 Sevcon (To Sevcon, J11), M4 Steering (To Steering, J12),
M2 Safety (To Safety, J10).

Colours: red = cut through, blue = score/engrave (board outlines and labels).
All strokes 0.1 mm. No paint-order, filters or blend modes (Illustrator).

Run from the repo root:  python3 control/pcb/tools/make_mount_plate.py
"""
import re
from pathlib import Path

PCB = Path(__file__).resolve().parents[1]

# (folder, label, column) ; left column listed top to bottom
BOARDS = [
    ("drive-sevcon-m3-revB", "M3 Sevcon", "left"),
    ("drive-steering-m4", "M4 Steering", "left"),
    ("drive-safety-m2-revA", "M2 Safety", "left"),
    ("drive-core-m1", "M1 Core", "right"),
]

MARGIN = 8.0        # plate edge to nearest board edge
GAP = 10.0          # between boards in the left column
COL_GAP = 12.0      # between the left column and M1
CORNER_R = 4.0      # plate corner radius
HOLE_D = 3.2        # board holes on the plate: M3 clearance, same as the boards
PLATE_HOLE_D = 4.3  # holes to fix the plate itself (M4 or #8 screw)
PLATE_HOLE_INSET = 4.5

CUT = "#FF0000"
SCORE = "#0000FF"
SW = 0.1


def read_board(folder):
    text = (PCB / folder / f"{folder}.kicad_pcb").read_text()
    xs, ys = [], []
    for blk in re.findall(r"\(gr_(?:line|rect)\s*\(start [^)]*\)\s*\(end [^)]*\).*?\(layer \"[^\"]+\"\)", text, re.S):
        if '"Edge.Cuts"' not in blk:
            continue
        s = re.search(r"\(start ([-\d.]+) ([-\d.]+)\)", blk)
        e = re.search(r"\(end ([-\d.]+) ([-\d.]+)\)", blk)
        xs += [float(s[1]), float(e[1])]
        ys += [float(s[2]), float(e[2])]
    if not xs:
        raise SystemExit(f"{folder}: no Edge.Cuts outline found")
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    holes = []
    for blk in re.split(r"\n\t\(footprint ", text)[1:]:
        if not blk.startswith('"MountingHole:'):
            continue
        at = re.search(r"^\s*\(at ([-\d.]+) ([-\d.]+)", blk, re.M)
        drill = re.search(r"\(drill ([\d.]+)\)", blk)
        holes.append((float(at[1]) - x0, float(at[2]) - y0, float(drill[1])))
    return {"w": x1 - x0, "h": y1 - y0, "holes": holes}


def fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def main():
    boards = {f: read_board(f) for f, _, _ in BOARDS}
    left = [(f, l) for f, l, c in BOARDS if c == "left"]
    right = [(f, l) for f, l, c in BOARDS if c == "right"]
    left_w = max(boards[f]["w"] for f, _ in left)
    left_h = sum(boards[f]["h"] for f, _ in left) + GAP * (len(left) - 1)
    m1 = boards[right[0][0]]
    plate_w = MARGIN * 2 + left_w + COL_GAP + m1["w"]
    plate_h = MARGIN * 2 + max(left_h, m1["h"])

    placed = []  # (folder, label, x, y)
    y = MARGIN
    for f, l in left:
        b = boards[f]
        # right-align the left column against M1 so the cables stay short
        placed.append((f, l, MARGIN + left_w - b["w"], y))
        y += b["h"] + GAP
    placed.append((right[0][0], right[0][1], MARGIN + left_w + COL_GAP,
                   (plate_h - m1["h"]) / 2))

    out = []
    a = out.append
    a('<?xml version="1.0" encoding="UTF-8"?>')
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(plate_w)}mm" height="{fmt(plate_h)}mm" '
      f'viewBox="0 0 {fmt(plate_w)} {fmt(plate_h)}">')
    a(f'<title>Drive board mounting plate, {fmt(plate_w)} x {fmt(plate_h)} mm</title>')

    # Cut layer: plate outline and every hole
    a(f'<g id="cut" fill="none" stroke="{CUT}" stroke-width="{SW}">')
    a(f'<rect x="0" y="0" width="{fmt(plate_w)}" height="{fmt(plate_h)}" rx="{CORNER_R}" ry="{CORNER_R}"/>')
    for f, l, bx, by in placed:
        for hx, hy, d in boards[f]["holes"]:
            a(f'<circle cx="{fmt(bx + hx)}" cy="{fmt(by + hy)}" r="{fmt(HOLE_D / 2)}"/>')
    i = PLATE_HOLE_INSET
    for cx, cy in [(i, i), (plate_w - i, i), (i, plate_h - i), (plate_w - i, plate_h - i)]:
        a(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(PLATE_HOLE_D / 2)}"/>')
    a('</g>')

    # Score layer: board outlines and labels
    a(f'<g id="score" fill="none" stroke="{SCORE}" stroke-width="{SW}">')
    for f, l, bx, by in placed:
        b = boards[f]
        a(f'<rect x="{fmt(bx)}" y="{fmt(by)}" width="{fmt(b["w"])}" height="{fmt(b["h"])}"/>')
    a('</g>')
    a(f'<g id="labels" fill="{SCORE}" stroke="none" font-family="Helvetica, Arial, sans-serif" text-anchor="middle">')
    for f, l, bx, by in placed:
        b = boards[f]
        cx, cy = bx + b["w"] / 2, by + b["h"] / 2
        a(f'<text x="{fmt(cx)}" y="{fmt(cy)}" font-size="6">{l}</text>')
        a(f'<text x="{fmt(cx)}" y="{fmt(cy + 6)}" font-size="3.5">{fmt(b["w"])} x {fmt(b["h"])} mm</text>')
    a('</g>')
    a('</svg>')

    dest = PCB / "drive-board-plate.svg"
    dest.write_text("\n".join(out) + "\n")
    print(f"{dest.relative_to(PCB.parents[1])}: plate {fmt(plate_w)} x {fmt(plate_h)} mm")
    for f, l, bx, by in placed:
        b = boards[f]
        print(f"  {l:12s} {fmt(b['w'])} x {fmt(b['h'])} mm at ({fmt(bx)}, {fmt(by)}), "
              f"{len(b['holes'])} holes")


if __name__ == "__main__":
    main()
