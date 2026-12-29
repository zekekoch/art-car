#!/usr/bin/env python3
"""Work out a generated schematic's connections from where its pins, wires and labels are, and compare them with
the generator's own netlist (make_sch.py --netlist).

A KiCad 7 session takes the netlist from the generator, so two wires that touch by accident on the sheet are not
seen until KiCad 8 or newer reads the schematic. This finds them without KiCad.

usage: check_sch_geometry.py <board folder>     (reads <name>.kicad_sch and docs/netlist.net, changes nothing)
"""
import collections, math, os, sys
P = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(P, "tools"))
from sexpr import parse, find, findall

sch = parse(open(os.path.join(P, os.path.basename(P) + ".kicad_sch")).read())[0]
net = parse(open(os.path.join(P, "docs", "netlist.net")).read())[0]
val = lambda node, key: (find(node, key) or ["", ""])[1]
pt = lambda a: (round(float(a[1]), 2), round(float(a[2]), 2))
lib = {s[1]: s for s in findall(find(sch, "lib_symbols"), "symbol")}

pins = []                                        # (ref, pin number, point, library id)
for s in findall(sch, "symbol"):
    lid, unit, at = val(s, "lib_id"), int(val(s, "unit")), find(s, "at")
    ref = [p[2] for p in findall(s, "property") if p[1] == "Reference"][0]
    X, Y, rot = float(at[1]), float(at[2]), math.radians(float(at[3]))
    flip = -1 if find(s, "mirror") else 1
    for sub in findall(lib[lid], "symbol"):
        if int(sub[1].rsplit("_", 2)[1]) not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            a = find(p, "at")
            x, y = flip * float(a[1]), float(a[2])
            pins.append((ref, val(p, "number"), (round(X + x * math.cos(rot) - y * math.sin(rot), 2),
                                                 round(Y - x * math.sin(rot) - y * math.cos(rot), 2)), lid))
wires = [[pt(q) for q in findall(find(w, "pts"), "xy")] for w in findall(sch, "wire")]
labels = [(l[1], pt(find(l, "at"))) for l in findall(sch, "label")]

up = {}
def top(k):
    up.setdefault(k, k)
    while up[k] != k:
        k = up[k]
    return k
def on(p, w):
    (a, b), (c, d) = w
    return (min(a, c) - .01 <= p[0] <= max(a, c) + .01 and min(b, d) - .01 <= p[1] <= max(b, d) + .01
            and abs((c - a) * (p[1] - b) - (d - b) * (p[0] - a)) < .02)
points = {q for w in wires for q in w} | {p[2] for p in pins} | {q for _, q in labels}
for i, w in enumerate(wires):
    for q in points:
        if on(q, w):
            up[top(q)] = top(("wire", i))

names = collections.defaultdict(set)
for n, q in labels:
    names[top(q)].add(n)
for ref, n, q, lid in pins:
    if lid.startswith("power:") and lid != "power:PWR_FLAG":
        names[top(q)].add(lid.split(":")[1])
want = {}
for n in findall(find(net, "nets"), "net"):
    for x in findall(n, "node"):
        name = val(n, "name").lstrip("/")
        want[val(x, "ref"), val(x, "pin")] = set() if name.startswith("unconnected") else {name}

bad = 0
for group in {frozenset(v) for v in names.values() if len(v) > 1}:
    bad += 1
    print("touching on the sheet: " + ", ".join(sorted(group)))
for ref, n, q, lid in sorted(pins):
    if not ref.startswith(("#", "H")) and names[top(q)] != want.get((ref, n)):
        bad += 1
        print("%s pin %s at %s: sheet %s, generator %s" % (ref, n, q, sorted(names[top(q)]), sorted(want.get((ref, n), ["no such pin"]))))
print("%d pins, %d differences" % (len(pins), bad))
sys.exit(bad > 0)
