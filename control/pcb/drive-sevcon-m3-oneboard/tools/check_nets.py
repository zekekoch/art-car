"""Netlist checks for the one-board M3, written out to docs/net-check.txt.

KiCad's own ERC (kicad-cli sch erc, KiCad 8 and up) is the reference; tools/build.sh runs it
when the CLI has it. This script adds checks ERC doesn't make and covers for a KiCad 7 CLI:

1. Every part on the board has a footprint.
2. No net has only one connection, and no pin is left unconnected.
3. Every net with a power input pin has a power output pin or a PWR_FLAG on it.
4. No net has two outputs.
5. Isolation: with the bridging parts (U1, U3, U5, U6, PS1) taken out, GND and ISO_GND
   fall into separate groups, every net belongs to one of the two (J63's and J66's nets count as battery
   side: they are only contact pairs on the board, wired to the Sevcon), and each bridging part
   has the pins listed in BRIDGE on each side.

usage: check_nets.py <project dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

P = sys.argv[1]
NAME = "drive-sevcon-m3-oneboard"
net = parse(open(P + "/docs/netlist.net").read())[0]
sch = parse(open(P + "/%s.kicad_sch" % NAME).read())[0]

BRIDGE = {   # part: (pins on the logic side, pins on the battery side)
    "U5": ({"1", "2", "3", "4"}, {"5", "6", "7", "8"}),
    "U6": ({"1", "2", "3", "4"}, {"5", "6", "7", "8"}),
    "U1": ({"1", "2", "3", "4"}, {"5", "6", "7", "8"}),
    "U3": ({"1", "2", "3", "4"}, {"5", "6", "7", "8"}),
    "PS1": ({"1", "2"}, {"3", "4"}),
}

out, bad = [], [0]
def say(s=""):
    out.append(s)
def fail(s):
    bad[0] += 1
    out.append("  FAIL " + s)

def val(node, key):
    e = find(node, key)
    return e[1] if e else ""

comps = {val(c, "ref"): c for c in findall(find(net, "components"), "comp")}
nets = {}
for n in findall(find(net, "nets"), "net"):
    name = val(n, "name").lstrip("/")
    nets[name] = [(val(x, "ref"), val(x, "pin"), val(x, "pintype")) for x in findall(n, "node")]

# PWR_FLAG nets, from the schematic: a flag's pin is at its origin, a wire stub runs to a label or power symbol
pt = lambda a: (round(float(a[1]), 2), round(float(a[2]), 2))
labels = {pt(find(l, "at")): l[1] for l in findall(sch, "label")}
power_at = {}
flags = []
for s in findall(sch, "symbol"):
    lid = val(s, "lib_id")
    if lid == "power:PWR_FLAG":
        flags.append(pt(find(s, "at")))
    elif lid.startswith("power:"):
        power_at[pt(find(s, "at"))] = [p[2] for p in findall(s, "property") if p[1] == "Value"][0]
ends = {}
for w in findall(sch, "wire"):
    a, b = [pt(x) for x in findall(find(w, "pts"), "xy")]
    ends.setdefault(a, []).append(b); ends.setdefault(b, []).append(a)
flagged = set()
for f in flags:
    for e in ends.get(f, []):
        n = labels.get(e) or power_at.get(e)
        if n:
            flagged.add(n)

# J63's fourth pin carries a no-connect flag in the schematic; nothing else may be unconnected.
UNUSED = {"unconnected-(J63-Pin_4-Pad4)"}
say("One-board M3 netlist checks (tools/check_nets.py)")
say("%d parts, %d nets" % (len(comps), len(nets)))
say()
say("1. Footprints")
for r, c in sorted(comps.items()):
    if not val(c, "footprint"):
        fail("%s has no footprint" % r)
say()
say("2. Connections")
for n, nodes in sorted(nets.items()):
    if n in UNUSED:
        continue
    if n.startswith("unconnected") or n.startswith("Net-("):
        fail("unnamed or unconnected net %s: %s" % (n, nodes))
    elif len(nodes) < 2:
        fail("net %s has one connection: %s" % (n, nodes))
say()
say("3. Power inputs driven (flags on: %s)" % ", ".join(sorted(flagged)))
for n, nodes in sorted(nets.items()):
    types = [t for _, _, t in nodes]
    if "power_in" in types and "power_out" not in types and n not in flagged:
        fail("net %s has power inputs and nothing driving it" % n)
say()
say("4. Output conflicts")
for n, nodes in sorted(nets.items()):
    drivers = [(r, p) for r, p, t in nodes if t in ("output", "power_out")]
    if len(drivers) > 1:
        fail("net %s has %d outputs: %s" % (n, len(drivers), drivers))
say()
say("5. Isolation")
parent = {n: n for n in nets}
def root(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
by_part = {}
for n, nodes in nets.items():
    for r, p, _ in nodes:
        by_part.setdefault(r, []).append((p, n))
for r, pins in by_part.items():
    if r in BRIDGE:
        continue
    for _, n in pins[1:]:
        parent[root(n)] = root(pins[0][1])
# J63 and J66 carry only contact pairs, so nothing on the board ties it to ISO_GND, but its far end is the
# Sevcon and B1-: count it on the battery side.
for j in ("J63", "J66"):
    for _, n in by_part.get(j, []):
        parent[root(n)] = root("ISO_GND")
g, b = root("GND"), root("ISO_GND")
if g == b:
    fail("GND and ISO_GND are joined without going through a bridging part")
logic = sorted(n for n in nets if root(n) == g)
batt = sorted(n for n in nets if root(n) == b)
for n in nets:
    if n in UNUSED:
        continue
    if root(n) not in (g, b):
        fail("net %s is in neither zone" % n)
say("  logic zone (%d nets): %s" % (len(logic), " ".join(logic)))
say("  battery zone (%d nets): %s" % (len(batt), " ".join(batt)))
for r, (lp, bp) in BRIDGE.items():
    for p, n in by_part.get(r, []):
        side = "logic" if root(n) == g else "battery"
        want = "logic" if p in lp else "battery" if p in bp else "?"
        if side != want:
            fail("%s pin %s (%s) is on the %s side, expected %s" % (r, p, n, side, want))
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
