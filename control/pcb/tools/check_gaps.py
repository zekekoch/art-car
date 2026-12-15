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
  - more than ALONE mm from any pad gap under WIDE_ENOUGH.

The fix is in the layout (Zeke, 4 December 2026): move the track so the gap is CLEAR mm or
more. "Use detail tool everywhere" is not the answer: it takes M4's traces from 7 min 35 s
to 11 min and wears the 1/64" end mill. CLEAR is a first figure, not a tested one: after
re-routing, look at each place in Bantam's preview for a wing on the pad pointing at a
bump on the track.

The rule comes from one bridge and six inspected places; expect it to need tuning. It
reports and exits 0. --strict exits 1 when anything is listed; a new board's build uses it.

The check copies the board to a temporary folder, runs KiCad's DRC there with a clearance
rule of just over WIDEST, and reads the actual gaps out of the report. The board itself is
not touched. kicad-cli comes from KICAD_CLI, KICAD_APP or /Applications/KiCad/KiCad.app.
Positions are mm from the board's top-left corner, as in the board READMEs.
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

WIDE_ENOUGH = 0.794     # mm, the 1/32" end mill: it fits any gap this wide
WIDEST = 1.10           # mm, above this no sliver has been seen
ALONE = 3.0             # mm to the nearest pad gap the 1/32" cannot enter
CLEAR = 1.3             # mm, what a listed gap is opened to


def cli():
    if os.environ.get("KICAD_CLI"):
        return os.environ["KICAD_CLI"]
    app = os.environ.get("KICAD_APP", "/Applications/KiCad/KiCad.app")
    path = os.path.join(app, "Contents/MacOS/kicad-cli")
    return path if os.path.exists(path) else "kicad-cli"


def origin(text):
    """Top-left corner of the outline, from the Edge.Cuts lines."""
    xs, ys = [], []
    for block in re.findall(r"\(gr_(?:line|rect)\b.*?\(layer \"Edge\.Cuts\"\)", text, re.S):
        for x, y in re.findall(r"\((?:start|end) ([-\d.]+) ([-\d.]+)\)", block):
            xs.append(float(x))
            ys.append(float(y))
    return (min(xs), min(ys)) if xs else (0.0, 0.0)


def describe(line, ox, oy):
    pos = re.search(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", line)
    net = re.search(r"\[(.*?)\]", line)
    pad = re.search(r"[Pp]ad (\S+) \[.*?\] of (\S+)", line)
    what = f"{pad.group(2)} pin {pad.group(1)}" if pad else "track"
    name = f"{what} {net.group(1).lstrip('/') if net else '?'}"
    at = (float(pos.group(1)) - ox, float(pos.group(2)) - oy) if pos else None
    return name, at, bool(pad)


def all_gaps(board):
    """(gap, (name, at, is_pad), (name, at, is_pad)) for every pair of nets closer than WIDEST."""
    with open(board) as f:
        ox, oy = origin(f.read())
    stem = os.path.splitext(os.path.basename(board))[0]
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(board, tmp)
        pro = os.path.splitext(board)[0] + ".kicad_pro"
        if os.path.exists(pro):
            shutil.copy(pro, tmp)
        with open(os.path.join(tmp, stem + ".kicad_dru"), "w") as f:
            f.write(f"(version 1)\n(rule mill_gap (constraint clearance (min {WIDEST + 0.005:.3f}mm)))\n")
        report = os.path.join(tmp, "drc.txt")
        # --all-track-errors: without it KiCad reports one clearance entry per track segment, so a pad's narrowest
        # gap can go unreported and the pad is then listed for a wider one (M5 rev B, 15 December 2026)
        for extra in (["--all-track-errors"], []):          # a kicad-cli without the option still gives the short report
            subprocess.run([cli(), "pcb", "drc", "--severity-all"] + extra + ["-o", report, os.path.join(tmp, stem + ".kicad_pcb")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(report):
                break
        if not os.path.exists(report):
            sys.exit("check_gaps: kicad-cli did not write a DRC report; the gaps were not checked")
        with open(report) as f:
            text = f.read()
    out = []
    for item in re.split(r"\n(?=\[)", text):
        m = re.search(r"actual ([\d.]+) ?mm", item)
        if "mill_gap" not in item or not m:
            continue
        lines = [ln.strip() for ln in item.splitlines() if ln.strip().startswith("@(")][:2]
        if len(lines) == 2:
            out.append((float(m.group(1)), describe(lines[0], ox, oy), describe(lines[1], ox, oy)))
    return out


def gaps(board):
    """(gap, pad name, track name, pad position, distance to the nearest narrow pad gap), narrowest first."""
    every = all_gaps(board)
    # where the 1/64" end mill has to cut: pads in a gap the 1/32" cannot enter
    narrow = [s[1] for g, a, b in every if g < WIDE_ENOUGH for s in (a, b) if s[2] and s[1]]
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
