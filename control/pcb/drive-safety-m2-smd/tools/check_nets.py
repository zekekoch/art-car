"""Netlist checks for M2 Safety, surface-mount layout, written out to docs/net-check.txt.

1. Every part has a footprint.
2. No net has only one connection, and no pin is left unconnected.
3. The circuit is rev A's: every pin of every part is on the net it is on in
   ../drive-safety-m2-revA/docs/netlist.net, and neither board has a part the other lacks.
   The firmware and the cables to M1, M3 and M5 therefore carry over unchanged.
4. From Core (J40) carries the same net on each pin as Core's Safety connector (J10), read from
   ../drive-core-m1/docs/netlist.net.

usage: check_nets.py <project dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

P = sys.argv[1]
out, bad = [], [0]
def say(s=""):
    out.append(s)
def fail(s):
    bad[0] += 1
    out.append("  FAIL " + s)
def val(node, key):
    e = find(node, key)
    return e[1] if e else ""
def load(path):
    nl = parse(open(path).read())[0]
    comps = {val(c, "ref"): c for c in findall(find(nl, "components"), "comp")}
    pins, nets = {}, {}
    for n in findall(find(nl, "nets"), "net"):
        name = val(n, "name").lstrip("/")
        for x in findall(n, "node"):
            pins[(val(x, "ref"), val(x, "pin"))] = name
            nets.setdefault(name, []).append((val(x, "ref"), val(x, "pin")))
    return comps, pins, nets

comps, pins, nets = load(P + "/docs/netlist.net")
say("M2 Safety (surface-mount) netlist checks (tools/check_nets.py)")
say("%d parts, %d nets" % (len(comps), len(nets)))
say()
say("1. Footprints")
for r, c in sorted(comps.items()):
    if not val(c, "footprint"):
        fail("%s has no footprint" % r)
say()
say("2. Connections")
for n, nodes in sorted(nets.items()):
    if n.startswith("unconnected") or n.startswith("Net-("):
        fail("unnamed or unconnected net %s: %s" % (n, nodes))
    elif len(nodes) < 2:
        fail("net %s has one connection: %s" % (n, nodes))
say()
say("3. Same circuit as rev A (../drive-safety-m2-revA)")
acomps, apins, _ = load(os.path.join(P, "..", "drive-safety-m2-revA", "docs", "netlist.net"))
for r in sorted(set(comps) ^ set(acomps)):
    fail("%s is on only one of the two boards" % r)
diff = [k for k in sorted(set(pins) | set(apins)) if pins.get(k) != apins.get(k)]
for k in diff:
    fail("%s pin %s is %s here and %s on rev A" % (k[0], k[1], pins.get(k), apins.get(k)))
if not diff:
    say("  %d pins, all on rev A's nets" % len(pins))
say()
say("4. From Core (J40) mates Core's Safety connector (J10) pin for pin")
_, cpins, _ = load(os.path.join(P, "..", "drive-core-m1", "docs", "netlist.net"))
mine = {p: n for (r, p), n in pins.items() if r == "J40"}
theirs = {p: n for (r, p), n in cpins.items() if r == "J10"}
if sorted(mine) != sorted(theirs):
    fail("J40 has pins %s, Core J10 has %s" % (sorted(mine), sorted(theirs)))
for p in sorted(theirs, key=int):
    if mine.get(p) != theirs[p]:
        fail("J40 pin %s is %s, Core J10 pin %s is %s" % (p, mine.get(p), p, theirs[p]))
    else:
        say("  pin %2s  %s" % (p, theirs[p]))
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
