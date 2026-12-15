"""Netlist checks for M4 Steering, written out to docs/net-check.txt.

KiCad's own ERC (kicad-cli sch erc, KiCad 8 and up) is the reference; tools/build.sh runs it
when the CLI has it. This script adds checks ERC doesn't make and covers for a KiCad 7 CLI:

1. Every part on the board has a footprint.
2. No net has only one connection, and no pin is left unconnected.
3. Every net with a power input pin has a power output pin or a PWR_FLAG on it.
4. No net has two outputs.
5. From Core (J20) carries the same net on each pin as Core's Steering connector (J12), read from
   ../drive-core-m1/docs/netlist.net, so the cable between them runs 1:1.

usage: check_nets.py <project dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

P = sys.argv[1]
NAME = "drive-steering-m4"
net = parse(open(P + "/docs/netlist.net").read())[0]
sch = parse(open(P + "/%s.kicad_sch" % NAME).read())[0]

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

# The fourth buffer's output (U1 pin 11) carries a no-connect flag in the schematic; nothing else may be unconnected.
UNUSED = {n for n in nets if n.startswith("unconnected-(U1") and "Pad11" in n}
say("M4 Steering netlist checks (tools/check_nets.py)")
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
say("5. From Core (J20) mates Core's Steering connector (J12) pin for pin")
core = parse(open(os.path.join(P, "..", "drive-core-m1", "docs", "netlist.net")).read())[0]
def pins_of(nl, ref):
    out = {}
    for n in findall(find(nl, "nets"), "net"):
        for x in findall(n, "node"):
            if val(x, "ref") == ref:
                out[val(x, "pin")] = val(n, "name").lstrip("/")
    return out
mine, theirs = pins_of(net, "J20"), pins_of(core, "J12")
SAME = {"+3V3_B": "+3V3"}          # Core's second Teensy 3V3 pin has its own net name there
if sorted(mine, key=int) != sorted(theirs, key=int):
    fail("J20 has pins %s, Core J12 has %s" % (sorted(mine), sorted(theirs)))
for p in sorted(theirs, key=int):
    want = SAME.get(theirs[p], theirs[p])
    if mine.get(p) != want:
        fail("J20 pin %s is %s, Core J12 pin %s is %s" % (p, mine.get(p), p, theirs[p]))
    else:
        say("  pin %2s  %s" % (p, want))
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
