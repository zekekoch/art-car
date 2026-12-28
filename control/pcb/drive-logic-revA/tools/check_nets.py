"""Netlist checks for the Logic board, written out to docs/net-check.txt.

KiCad's own ERC (kicad-cli sch erc, KiCad 8 and up) is the reference; tools/build.sh runs it when the CLI has it.
This script adds checks ERC doesn't make and covers for a KiCad 7 CLI:

1. Every part on the board has a footprint.
2. No net has only one connection, and no pin is left unconnected but the ones listed in UNUSED.
3. Every net with a power input pin has a power output pin or a PWR_FLAG on it.
4. No net has two outputs.
5. Against the three boards this one replaces: M1's parts keep their numbers, M2's are 200 higher, M4's 400 higher.
   Every pair of pins that was joined there is joined here (through the 0 ohm jumpers), and no two nets that were
   separate there are joined here, apart from the ones listed in JOINED: the cables that became tracks.
6. To Outputs (J2) carries the 16 nets in the order agreed with the Outputs board.

usage: check_nets.py <project dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *
from jumpers import JUMPERS

P = sys.argv[1]
NAME = "drive-logic-revA"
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
def read_nets(nl):
    r = {}
    for n in findall(find(nl, "nets"), "net"):
        r[val(n, "name").lstrip("/")] = [(val(x, "ref"), val(x, "pin"), val(x, "pintype")) for x in findall(n, "node")]
    return r
comps = {val(c, "ref"): c for c in findall(find(net, "components"), "comp")}
nets = read_nets(net)

# PWR_FLAG nets, from the schematic: a flag's pin is at its origin, a wire stub runs to a label or power symbol
pt = lambda a: (round(float(a[1]), 2), round(float(a[2]), 2))
labels = {pt(find(l, "at")): l[1] for l in findall(sch, "label")}
power_at, flags, ends = {}, [], {}
for s in findall(sch, "symbol"):
    lid = val(s, "lib_id")
    if lid == "power:PWR_FLAG":
        flags.append(pt(find(s, "at")))
    elif lid.startswith("power:"):
        power_at[pt(find(s, "at"))] = [p[2] for p in findall(s, "property") if p[1] == "Value"][0]
for w in findall(sch, "wire"):
    a, b = [pt(x) for x in findall(find(w, "pts"), "xy")]
    ends.setdefault(a, []).append(b); ends.setdefault(b, []).append(a)
flagged = {labels.get(e) or power_at.get(e) for f in flags for e in ends.get(f, [])} - {None}

say("Logic board netlist checks (tools/check_nets.py)")
say("%d parts, %d nets" % (len(comps), len(nets)))
say()
say("1. Footprints")
for r, c in sorted(comps.items()):
    if not val(c, "footprint"):
        fail("%s has no footprint" % r)
say()
say("2. Connections")
unused = {}
for n, nodes in sorted(nets.items()):
    if n.startswith("unconnected"):
        unused.setdefault(nodes[0][0], []).append(nodes[0][1])
    elif n.startswith("Net-("):
        fail("unnamed net %s: %s" % (n, nodes))
    elif len(nodes) < 2:
        fail("net %s has one connection: %s" % (n, nodes))
for r, pins in sorted(unused.items()):
    say("  unused pins on %s: %s" % (r, ", ".join(pins)))
    if r not in ("U1", "U4", "U401"):          # the Teensy's spare pins, U4's Vref, the buffer's fourth output
        fail("%s has an unconnected pin" % r)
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
say("5. Against M1, M2 and M4")
whole = {}                                      # net -> name of the net it belongs to with the jumpers fitted
def top(n):
    while n in whole:
        n = whole[n]
    return n
for ref, a, b, size, why in JUMPERS:
    if top(a) != top(b):
        whole[top(b)] = top(a)
here = {(r, p): top(n) for n, nodes in nets.items() for r, p, t in nodes}
OLD = [("drive-core-m1", 0), ("drive-safety-m2-revA", 200), ("drive-steering-m4", 400)]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "replaced.py")).read())   # GONE, MOVED, JOINED, SKIP
def newref(ref, off):
    k = ref.rstrip("0123456789")
    return k + str(int(ref[len(k):]) + off)
for folder, off in OLD:
    old = read_nets(parse(open(os.path.join(P, "..", folder, "docs", "netlist.net")).read())[0])
    gone, seen, checked = set(), {}, 0
    for n, nodes in sorted(old.items()):
        if n.startswith("unconnected"):
            continue
        got = {}
        for r, p, t in nodes:
            if (folder, r, p) in SKIP:
                continue
            q = MOVED.get((folder, r, p), (newref(r, off), p))
            if q[0] in GONE:
                continue
            if q[0] not in comps:
                gone.add(r); continue
            got.setdefault(here.get(q, "nothing"), []).append("%s.%s" % q)
        checked += sum(len(v) for v in got.values())
        if len(got) > 1:
            fail("%s: net %s is split here: %s" % (folder, n, got))
        for g in got:
            seen.setdefault(g, set()).add(n)
    for g, olds in sorted(seen.items()):
        if len(olds) > 1 and frozenset(olds) not in JOINED:
            fail("%s: nets %s are one net here, %s" % (folder, sorted(olds), g))
    say("  %s: %d pins compared; parts not on this board: %s" % (folder, checked, ", ".join(sorted(gone)) or "none"))
say()
say("6. To Outputs (J2)")
WANT = ["THROTTLE_PWM", "SUPPLY_SENSE", "BRAKE_CS", "+5V", "BRAKE_PWM", "NEUTRAL", "BRAKE_DIR", "APPLY",
        "BRAKE_FAULT", "+5V_SAFE", "REV", "GND", "FS1", "GND", "FWD", "GND"]
for i, w in enumerate(WANT):
    g = here.get(("J2", str(i + 1)))
    say("    pin %2d  %s" % (i + 1, g))
    if g != w:
        fail("J2 pin %d is %s, agreed %s" % (i + 1, g, w))
say()
say("Result: %s" % ("PASS, 0 problems" if not bad[0] else "%d problems" % bad[0]))
open(P + "/docs/net-check.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(1 if bad[0] else 0)
