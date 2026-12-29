#!/usr/bin/env python3
"""Check a routed board's tracks against control/pcb/CLAUDE.md, Layout.

    <KiCad's python> check_tracks.py <board.kicad_pcb> [report.txt]

Lists, for each net:
  ANGLE   a straight piece over 1 mm that is not horizontal, vertical or at 45 degrees
          (rounded corners are chains of shorter pieces, so they do not count)
  NECK    a thinner stretch that has wider track of its net at two or more ends
  CHANGE  a place where a wide track meets a thinner branch: each needs a reason in the README
ANGLE and NECK are faults and set the exit code. CHANGE is a list to read.
Positions are mm from the board's top-left corner, seen from the top.
"""
import collections, math, sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
box = b.GetBoardEdgesBoundingBox()
ox, oy = box.GetX() / 1e6, box.GetY() / 1e6
mm = lambda p: (p.x / 1e6 - ox, p.y / 1e6 - oy)
out, bad = [], 0


def seg_dist(p, t):
    (ax, ay), (bx, by) = t["a"], t["b"]
    dx, dy = bx - ax, by - ay
    q = dx * dx + dy * dy
    k = 0 if q == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / q))
    return math.hypot(p[0] - ax - k * dx, p[1] - ay - k * dy)


pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        pads[p.GetNetname()].append(("%s pin %s" % (f.GetReference(), p.GetNumber()), p))
nets = collections.defaultdict(list)
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    a, c = t.GetStart(), t.GetEnd()
    on = [n for n, p in pads[t.GetNetname()] if p.HitTest(a) and p.HitTest(c)]
    nets[t.GetNetname()].append(dict(a=mm(a), b=mm(c), w=round(t.GetWidth() / 1e6, 2), ra=a, rb=c, on=on,
                                     layer=t.GetLayer(), l=math.hypot(*(u - v for u, v in zip(mm(a), mm(c))))))

for net, ts in sorted(nets.items()):
    for t in ts:
        dx, dy = abs(t["a"][0] - t["b"][0]), abs(t["a"][1] - t["b"][1])
        # 0.03 mm lets a track end on a pad's true centre from a 0.2 mm routing grid
        if t["l"] > 1 and min(dx, dy, abs(dx - dy)) > 0.03:
            bad += 1
            out.append("ANGLE  %-14s (%.1f, %.1f) to (%.1f, %.1f)" % ((net,) + t["a"] + t["b"]))
    ts = [t for t in ts if not t["on"]]          # pieces inside one pad change nothing
    if len({t["w"] for t in ts}) < 2:
        continue
    n = len(ts)
    adj = collections.defaultdict(dict)          # i -> {j: where they meet}
    for i in range(n):
        for j in range(n):
            if i != j and ts[i]["layer"] == ts[j]["layer"]:
                for p in (ts[i]["a"], ts[i]["b"]):
                    if seg_dist(p, ts[j]) < 0.06:
                        adj[i][j] = adj[j][i] = "(%.1f, %.1f)" % p
    for name, p in pads[net]:
        at = [i for i in range(n) if p.HitTest(ts[i]["ra"]) or p.HitTest(ts[i]["rb"])]
        for i in at:
            for j in at:
                if i != j:
                    adj[i][j] = name
    for w in sorted({t["w"] for t in ts})[:-1]:
        seen = set()
        for i in range(n):
            if ts[i]["w"] != w or i in seen:
                continue
            comp, todo, ends = {i}, [i], {}
            while todo:
                k = todo.pop()
                for j, where in adj[k].items():
                    if ts[j]["w"] > w:
                        ends[where] = ts[j]["w"]
                    elif ts[j]["w"] == w and j not in comp:
                        comp.add(j)
                        todo.append(j)
            seen |= comp
            size = sum(ts[k]["l"] for k in comp)
            at_pad = any(p.HitTest(q) for _, p in pads[net] for k in comp for q in (ts[k]["ra"], ts[k]["rb"]))
            if not ends or (size < 1.5 and at_pad and len(ends) == 1):   # the last bit of a track, on its pad's edge
                continue
            kind = "NECK" if len(ends) > 1 else "CHANGE"
            bad += kind == "NECK"
            out.append("%-6s %-14s %.2f to %.2f mm at %s; %.1f mm of thinner track" % (
                kind, net, max(ends.values()), w, " and ".join(sorted(ends)), size))

out.sort()
out.append("%d faults (ANGLE, NECK), %d width changes to explain" % (bad, sum(o.startswith("CHANGE") for o in out)))
text = "\n".join(out) + "\n"
print(text, end="")
if len(sys.argv) > 2:
    open(sys.argv[2], "w").write(text)
sys.exit(bad > 0)
