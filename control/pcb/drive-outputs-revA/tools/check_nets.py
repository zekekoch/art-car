"""Netlist checks for the Outputs board, written out to docs/net-check.txt.

KiCad's own ERC (kicad-cli sch erc, KiCad 8 and up) is the reference; tools/build.sh runs it
when the CLI has it. This script adds checks ERC doesn't make and covers for a KiCad 7 CLI:

1. Every part on the board has a footprint.
2. No net has only one connection, and no pin is left unconnected.
3. Every net with a power input pin has a power output pin or a PWR_FLAG on it.
4. No net has two outputs.
5. To Logic (J2) carries the agreed net on each pin (LINK below), and the same net as the Logic board's J2 where
   that board's docs/netlist.net is in the repo.
6. The 0 ohm jumpers join exactly the pieces of copper that are one net, each piece once (no loop).
7. Nothing but the isolators joins the battery side to the logic side.

usage: check_nets.py <project dir>
"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

P = sys.argv[1]
NAME = "drive-outputs-revA"
# To Logic (J2), settled between the two boards on 28 December 2026
LINK = ["THROTTLE_PWM", "SUPPLY_SENSE", "BRAKE_CS", "+5V", "BRAKE_PWM", "NEUTRAL", "BRAKE_DIR", "APPLY",
        "BRAKE_FAULT", "+5V_SAFE", "REV", "GND", "FS1", "GND", "FWD", "GND"]
# one net in several pieces of copper, joined by the 0 ohm jumpers
PIECES = [{"GND", "GND_B", "GND_S", "GND_R", "GND_I", "GND_K", "GND_U3", "PGND"}, {"+5V", "+5V_I"},
          {"+5V_SAFE", "+5V_SAFE_I"}, {"FLT", "FLT_J"}]
ISOLATORS = {"U305", "U306", "U301", "PS301"}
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

# Pins that carry no-connect flags in the schematic; nothing else may be unconnected.
UNUSED = {n for n in nets if n.startswith("unconnected-") and nets[n][0][:2] in
          {("U301", "7"), ("U304", "2"), ("U304", "4"), ("U304", "6"), ("U501", "4"), ("U501", "7"), ("U502", "3V3"), ("U502", "VM")}}
say("Outputs board netlist checks (tools/check_nets.py)")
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
say("5. To Logic (J2)")
def pins_of(nl, ref):
    out = {}
    for n in findall(find(nl, "nets"), "net"):
        for x in findall(n, "node"):
            if val(x, "ref") == ref:
                out[val(x, "pin")] = val(n, "name").lstrip("/")
    return out
mine = pins_of(net, "J2")
for i, want in enumerate(LINK):
    p = str(i + 1)
    if mine.get(p) != want:
        fail("J2 pin %s is %s, agreed %s" % (p, mine.get(p), want))
    else:
        say("    pin %2s  %s" % (p, want))
others = sorted(glob.glob(os.path.join(P, "..", "drive-logic*", "docs", "netlist.net")))
for f in others:
    theirs = pins_of(parse(open(f).read())[0], "J2")
    for p in sorted(set(mine) | set(theirs), key=int):
        if mine.get(p) != theirs.get(p):
            fail("J2 pin %s is %s here and %s in %s" % (p, mine.get(p), theirs.get(p), f))
    say("  compared with %s" % os.path.relpath(f, P))
if not others:
    say("  the Logic board's netlist is not in the repo yet: checked against the agreed list only")
say()
say("6. Jumpers")
two = {}
for n, nodes in nets.items():
    for r, p, _ in nodes:
        two.setdefault(r, {})[p] = n
group = {}
def root(x):
    while group.get(x, x) != x:
        x = group[x]
    return x
for r in sorted(x for x in two if x.startswith("JP")):
    a_, b_ = two[r]["1"], two[r]["2"]
    if root(a_) == root(b_):
        fail("%s joins %s and %s, already joined: a loop" % (r, a_, b_))
    group[root(a_)] = root(b_)
    say("    %s  %s to %s" % (r, a_, b_))
made = {}
for n in nets:
    if n in group or n in group.values():
        made.setdefault(root(n), set()).add(n)
for m in made.values():
    if m not in PIECES:
        fail("jumpers join %s, not one of the expected sets" % sorted(m))
for m in PIECES:
    if m not in made.values():
        fail("%s are not all joined" % sorted(m))
say()
say("7. Isolation")
seen, todo = set(), ["ISO_GND"]
while todo:                                   # every net reached from ISO_GND through any part but an isolator
    n = todo.pop()
    if n in seen:
        continue
    seen.add(n)
    for r, p, _ in nets[n]:
        if r not in ISOLATORS:
            todo += two[r].values()
for r, side in (("U305", "5678"), ("U306", "5678"), ("U301", "5678"), ("PS301", "34")):
    for p in side:
        n = two[r].get(p)
        if n and not n.startswith("unconnected-"):
            todo += [n]
while todo:
    n = todo.pop()
    if n in seen:
        continue
    seen.add(n)
    for r, p, _ in nets[n]:
        if r not in ISOLATORS:
            todo += two[r].values()
logic = {two[r][p] for r, side in (("U305", "1234"), ("U306", "1234"), ("U301", "1234"), ("PS301", "12")) for p in side} | {"GND", "PGND", "VM", "+5V"}
for n in sorted(seen & logic):
    fail("net %s is reached from both sides" % n)
say("  %d nets on the battery side: %s" % (len(seen), ", ".join(sorted(seen))))
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
