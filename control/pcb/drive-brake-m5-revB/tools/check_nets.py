"""Netlist checks for M5 Brake, written out to docs/net-check.txt.

KiCad's own ERC (kicad-cli sch erc, KiCad 8 and up) is the reference; tools/build.sh runs it
when the CLI has it. This script adds checks ERC doesn't make and covers for a KiCad 7 CLI:

1. Every part on the board has a footprint.
2. No net has only one connection, and no pin is left unconnected.
3. Every net with a power input pin has a power output pin or a PWR_FLAG on it.
4. No net has two outputs.
5. Each cable runs 1:1: From Core (J30) carries the same net on each pin as Core's To Brake (J13), From Core
   power (J32) as Core's To Brake power (J15), and From Safety (J31) as Safety's To Brake (J42), read from
   those boards' docs/netlist.net.

usage: check_nets.py <project dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

P = sys.argv[1]
NAME = "drive-brake-m5-revB"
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

# The unused mux output (U1 pin 7) and the driver's 3V3 and VM outputs carry no-connect flags in the schematic;
# nothing else may be unconnected.
UNUSED = {n for n in nets if (n.startswith("unconnected-(U1") and ("Pad4)" in n or "Pad9)" in n)) or n in ("unconnected-(U2-3V3-Pad3V3)", "unconnected-(U2-VM-PadVM)",
                       "unconnected-(U2-Pad3V3)", "unconnected-(U2-PadVM)")}   # the second pair: KiCad 10's names
say("M5 Brake netlist checks (tools/check_nets.py)")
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
say("5. Cables run 1:1")
def pins_of(nl, ref):
    out = {}
    for n in findall(find(nl, "nets"), "net"):
        for x in findall(n, "node"):
            if val(x, "ref") == ref:
                out[val(x, "pin")] = val(n, "name").lstrip("/")
    return out
def mates(ref, what, folder, their_ref, their_what, same):
    other = parse(open(os.path.join(P, "..", folder, "docs", "netlist.net")).read())[0]
    mine, theirs = pins_of(net, ref), pins_of(other, their_ref)
    say("  %s (%s) with %s (%s)" % (what, ref, their_what, their_ref))
    if sorted(mine, key=int) != sorted(theirs, key=int):
        fail("%s has pins %s, %s has %s" % (ref, sorted(mine), their_ref, sorted(theirs)))
    for p in sorted(theirs, key=int):
        want = same.get(theirs[p], theirs[p])
        if mine.get(p) != want:
            fail("%s pin %s is %s, %s pin %s is %s" % (ref, p, mine.get(p), their_ref, p, theirs[p]))
        else:
            say("    pin %2s  %s" % (p, want))
mates("J30", "From Core", "drive-core-m1", "J13", "Core's To Brake", {})
# Core's ground arrives on the brake power cable; on M5 that copper is PGND, joined to GND inside the driver
mates("J32", "From Core power", "drive-core-m1", "J15", "Core's To Brake power", {"GND": "PGND"})
mates("J31", "From Safety", "drive-safety-m2-revA", "J42", "Safety's To Brake", {})
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
