#!/usr/bin/env python3
"""Draws docs/circuit.svg: the Logic board's circuit, block by block.

Each row is a run of parts from one net to another, left to right; a part hanging below a net goes to ground (or to
the net written under it). Where a net carries on in another block it has the same name there. Every row is checked
against docs/netlist.net: the script stops if a part is drawn on the wrong nets, twice, or not at all.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, findall

DOCS = os.path.join(HERE, "..", "docs")
nl = parse(open(os.path.join(DOCS, "netlist.net")).read())[0]
VAL = {find(c, "ref")[1]: find(c, "value")[1] for c in findall(find(nl, "components"), "comp")}
PINS = {}
# The halves of a net that a 0 ohm jumper joins again have one name in the drawing, except beside that jumper.
SAME = {"GND_T": "GND", "GND_B": "GND", "+5V_I": "+5V", "+5V_M": "+5V", "ENA_NJ": "ENA_N", "ALARM_INJ": "ALARM_IN"}
SPLITS = ("JP8", "JP10", "JP11", "JP12", "JP13", "JP14")
for n in findall(find(nl, "nets"), "net"):
    for x in findall(n, "node"):
        ref, nm = find(x, "ref")[1], find(n, "name")[1].lstrip("/")
        PINS.setdefault(ref, {})[find(x, "pin")[1]] = nm if ref in SPLITS else SAME.get(nm, nm)
NAMES = {"J6": "Control box", "J8": "Lights link", "J16": "To angle pot", "J17": "To actuator pot", "J209": "E-stop pole 2",
         "J207": "Neutral switch", "J403": "To CL86T driver", "J2": "To Outputs", "J243": "AVR ISP", "J21": "Spare Teensy pins"}
INK, GREY, NET = "#1d1d1f", "#6b7280", "#0b5cad"
o, drawn = [], {}

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def line(x1, y1, x2, y2, w=1.8, c=INK):
    o.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="%g" stroke-linecap="round"/>' % (x1, y1, x2, y2, c, w))
def text(x, y, s, size=12, c=INK, anchor="start", weight="normal"):
    o.append('<text x="%g" y="%g" font-size="%g" fill="%s" text-anchor="%s" font-weight="%s">%s</text>' % (x, y, size, c, anchor, weight, esc(s)))
def value(ref):
    v = VAL[ref].replace("uF", " µF")
    return v + " Ω" if ref[0] == "R" and v[-1].isdigit() else v
def check(ref, a, b):
    assert ref not in drawn, "%s is drawn twice" % ref
    got = sorted(PINS[ref].values())
    assert got == sorted([a, b]), "%s is on %s, drawn on %s" % (ref, got, sorted([a, b]))
    drawn[ref] = 1
LED = {"red": "#ef4444", "green": "#22c55e", "yellow": "#facc15"}
def symbol(ref, x, y, vert, first):
    """A two-pin part centred at (x, y), 40 long; first is the net at its left or upper end."""
    k = ref.rstrip("0123456789")
    def L(x1, y1, x2, y2, w=1.8):
        line(x + (y1 if vert else x1), y + (x1 if vert else y1), x + (y2 if vert else x2), y + (x2 if vert else y2), w)
    if k == "C":
        L(-20, 0, -3, 0); L(3, 0, 20, 0); L(-3, -10, -3, 10, 2.6); L(3, -10, 3, 10, 2.6)
    elif k == "D":
        cathode_first = PINS[ref]["1"] == first           # pad 1 is the cathode
        s = -1 if cathode_first else 1
        L(-20, 0, -8, 0); L(8, 0, 20, 0); L(8 * s, -8, 8 * s, 8, 2.2)
        p = [(-8 * s, -8), (-8 * s, 8), (8 * s, 0)]
        o.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.6"/>' % (" ".join("%g,%g" % ((x + b, y + a) if vert else (x + a, y + b)) for a, b in p), LED.get(VAL[ref], INK), INK))
    elif k == "JP" and VAL[ref] == "CAN term":
        L(-20, 0, -8, 0); L(8, 0, 20, 0); L(-8, -9, 8, -9)
        for d in (-8, 8):
            o.append('<circle cx="%g" cy="%g" r="4" fill="#fff" stroke="%s" stroke-width="1.8"/>' % (x if vert else x + d, y + d if vert else y, INK))
    else:
        L(-20, 0, -15, 0); L(15, 0, 20, 0)
        w, h = (12, 30) if vert else (30, 12)
        o.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" stroke="%s" stroke-width="1.8"/>' % (x - w / 2, y - h / 2, w, h, {"F": "#fef08a", "JP": "#ede9fe"}.get(k, "#fff"), INK))
def gnd(x, y):
    line(x - 9, y, x + 9, y); line(x - 5, y + 4, x + 5, y + 4); line(x - 2, y + 8, x + 2, y + 8)

STEP = 130
def row(x, y, items):
    """items: net, part, net, part, ... ; a net may be (net, [parts hanging below it], net at their far end)."""
    nets = [i if isinstance(i, tuple) else (i, [], "GND") for i in items[0::2]]
    parts = items[1::2]
    for i, (n, hang, far) in enumerate(nets):
        px = x + i * STEP
        o.append('<circle cx="%g" cy="%g" r="3.4" fill="%s"/>' % (px, y, NET))
        text(px, y - 11, n, 11.5, NET, "middle", "bold")
        for j, ref in enumerate(hang):
            hx = px + j * 62
            if j:
                line(px + (j - 1) * 62, y, hx, y)
            check(ref, n, far)
            symbol(ref, hx, y + 24, True, n); line(hx, y, hx, y + 4)
            text(hx + 11, y + 23, ref, 11, INK, "start", "bold"); text(hx + 11, y + 36, value(ref), 10.5)
            if far == "GND":
                gnd(hx, y + 44)
            else:
                text(hx, y + 57, far, 11, NET, "middle", "bold")
        if i < len(parts):
            ref = parts[i]; mx = px + STEP / 2
            check(ref, n, nets[i + 1][0])
            line(px, y, mx - 20, y); line(mx + 20, y, px + STEP, y)
            symbol(ref, mx, y, False, n)
            text(mx, y + 20, ref, 11, INK, "middle", "bold"); text(mx, y + 32, value(ref), 10.5, INK, "middle")
def chip(ref, x, y, w, left, right, sub=""):
    """A box with its pins: left and right are lists of (pin, name)."""
    assert ref not in drawn, ref
    drawn[ref] = 1
    h = max(len(left), len(right)) * 19 + 16
    o.append('<rect x="%g" y="%g" width="%g" height="%g" fill="#fef9c3" stroke="%s" stroke-width="2"/>' % (x, y, w, h, INK))
    title = NAMES.get(ref, VAL[ref])
    text(x + w / 2, y - 8, "%s (%s)" % (title, ref) if ref in NAMES else "%s  %s" % (ref, title), 12.5, INK, "middle", "bold")
    if sub:
        text(x + w / 2, y + h + 15, sub, 10.5, GREY, "middle")
    for side, pins in ((0, left), (1, right)):
        for i, (p, nm) in enumerate(pins):
            py = y + 18 + i * 19; net = PINS[ref][p]
            un = net.startswith("unconnected")
            ex = x + w if side else x; d = 1 if side else -1
            line(ex, py, ex + d * 18, py)
            text(ex - d * 5, py + 4, (p + " " + nm if not side else nm + " " + p).strip(), 10.5, INK, "end" if side else "start")
            text(ex + d * 22, py + 4, "not used" if un else net, 11.5, GREY if un else NET, "start" if side else "end", "normal" if un else "bold")
    return h
def allpins(ref, pins):
    assert sorted(pins, key=int) == sorted(PINS[ref], key=int), "%s: drawn pins %s, it has %s" % (ref, sorted(pins), sorted(PINS[ref]))
def conn(ref, x, y, w=120):
    ps = sorted(PINS[ref], key=int); allpins(ref, ps)
    return chip(ref, x, y, w, [], [(p, "") for p in ps])
def block(x, y, w, h, title, note=""):
    o.append('<rect x="%g" y="%g" width="%g" height="%g" rx="8" fill="none" stroke="#cbd5e1" stroke-width="1.5"/>' % (x, y, w, h))
    text(x + 14, y + 22, title, 14.5, INK, "start", "bold")
    for i, s in enumerate(note.split("\n") if note else []):
        text(x + 14, y + 40 + i * 15, s, 11.5, GREY)

W, H = 1960, 2010
o.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="Helvetica, Arial, sans-serif">' % (W, H, W, H))
o.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
text(30, 36, "Logic board rev A: circuit", 21, INK, "start", "bold")
text(30, 57, "Block by block. A blue name is a net: the same name in two blocks is the same net. Violet parts are 0 Ω jumpers that carry a net over other tracks. Checked against docs/netlist.net when it is drawn.", 12, GREY)

# ---- 5 V
block(30, 75, 930, 330, "5 V, from the Outputs board", "The converter is on the Outputs board; +5V arrives on To Outputs (J2 pin 4).")
row(80, 150, [("+5V", ["C4"], "GND"), "JP2", "+5V_L", "D4", "TEENSY_VIN"])
row(640, 150, ["+5V_L", "F1", "+5V_CTRL"])
row(640, 230, ["+5V_L", "F401", "+5V_DRV"])
row(80, 260, ["+5V", "JP4", "+5V_F", "F201", "LOOP_A"])
row(480, 220, [("+5V", ["C9"], "GND")])
chip("U3", 160, 330, 110, [("3", "IN")], [("2", "OUT"), ("1", "GND")])
row(420, 340, [("+3V3_SENS", ["C5"], "GND")])
row(560, 340, [("+3V3", ["C8"], "GND")])
row(700, 340, [("SUPPLY_SENSE", ["C6"], "GND")]); text(800, 365, "VM / 11, divided", 11, GREY); text(800, 380, "on the Outputs board", 11, GREY)

# ---- Teensy
U1L = [str(i) for i in range(1, 25)]; U1R = [str(i) for i in range(48, 24, -1)]
allpins("U1", U1L + U1R)
FN = {}
for n in findall(find(nl, "nets"), "net"):
    for x in findall(n, "node"):
        if find(x, "ref")[1] == "U1":
            FN[find(x, "pin")[1]] = find(x, "pinfunction")[1].rsplit("_", 1)[0].replace("{slash}", "/")
block(980, 75, 950, 547, "Teensy 4.1", "Each pin shows the Teensy's own pin name and, outside, the net. The number is the pad on the board.")
chip("U1", 1350, 142, 210, [(p, FN[p]) for p in U1L], [(p, FN[p]) for p in U1R])

conn("J21", 1000, 200, 125)
# ---- safety loop
block(30, 425, 930, 460, "Safety loop and +5V_SAFE (was M2)", "+5V runs out through the neutral switch and e-stop pole 2 and back as LOOP_C. Q202 passes it on as +5V_SAFE only while U201 holds EN high.")
conn("J207", 70, 510); conn("J209", 70, 615)
row(330, 520, [("LOOP_B", ["R201"], "GND"), "R206", "LOOPB_IN"])
row(640, 520, [("LOOP_C", ["R202"], "GND"), "R205", "LOOPC_IN"])
row(330, 625, ["LOOP_C", "R203", "LOOP_LED", "D201", "GND"])
row(80, 730, ["EN", "R207", ("Q1_B", ["R208"], "GND")])
chip("Q201", 370, 712, 90, [("1", "B")], [("3", "C"), ("2", "E")])
row(560, 722, ["Q1_C", "R209", ("Q2_B", ["R210"], "LOOP_C")])
chip("Q202", 785, 705, 80, [("2", "E"), ("1", "B")], [("3", "C")])
row(80, 825, [("+5V_SAFE", ["R211"], "GND"), "R212", "SAFE_LED", "D203", "GND"])
row(560, 835, ["+5V_SAFE", "R213", ("SAFE_OK", [], "GND")])

# ---- watchdog
block(980, 635, 950, 420, "Watchdog: ATtiny84A in a socket (was M2)", "Reads both loop poles and the Teensy's heartbeat; drives EN, the apply pulse and three LEDs.")
allpins("U201", [str(i) for i in range(1, 15)])
A = {"1": "VCC", "2": "PB0", "3": "PB1", "4": "RESET", "5": "PB2", "6": "PA7", "7": "PA6", "8": "PA5", "9": "PA4", "10": "PA3", "11": "PA2", "12": "PA1", "13": "PA0", "14": "GND"}
chip("U201", 1140, 710, 130, [(str(i), A[str(i)]) for i in range(1, 8)], [(str(i), A[str(i)]) for i in range(14, 7, -1)])
allpins("J243", [str(i) for i in range(1, 7)])
chip("J243", 1560, 710, 110, [("1", "MISO"), ("3", "SCK"), ("5", "RST")], [("2", "VCC"), ("4", "MOSI"), ("6", "GND")])
row(1480, 830, ["ISP_MISO", "JP7", "MISO_J"]); row(1700, 830, ["RESET_J", "JP6", ("RESET_N", ["R214"], "+5V")])
row(1040, 920, ["HB_T", "R20", ("HEARTBEAT", ["R204"], "GND")]); row(1340, 920, [("+5V", ["C203"], "GND")])
row(1480, 920, ["APPLY", "R215", "APPLY_LED", "D204", "GND"])
row(1040, 1010, ["HB_DRV", "R217", "HB_LED", "D202", "GND"]); row(1480, 1010, ["FLT_DRV", "R218", "FLT_LED", "D205", "GND"])

# ---- neutral, pots
block(30, 905, 930, 345, "NEUTRAL and SAFE_OK to the Teensy, and the two pots", "10 k over 18 k brings 5 V down to 3.2 V. Each wiper has 1 k and 0.1 µF at the Teensy pin; the 1 M pulls a broken wiper wire to 0 V.")
row(80, 975, [("NEUTRAL_J", ["R216"], "GND"), "JP3", "NEUTRAL", "R7", ("NEUTRAL_3V3", ["R8"], "GND")])
row(560, 975, ["SAFE_OK", "R5", ("SAFE_OK_3V3", ["R6"], "GND")])
conn("J16", 70, 1070); conn("J17", 70, 1175)
row(330, 1080, [("STEER_WIPER", ["R17"], "GND"), "R16", ("STEER_POT", ["C16"], "GND")])
row(330, 1185, [("ACT_WIPER_J", ["R19"], "GND"), "JP9", "ACT_WIPER", "R18", ("BRAKE_POT", ["C17"], "GND")])

# ---- CAN and lights
block(30, 1255, 930, 330, "Control box CAN and lights link (was M1)")
allpins("U4", [str(i) for i in range(1, 9)])
chip("U4", 170, 1310, 120, [("1", "D"), ("4", "R"), ("3", "VCC"), ("2", "GND")], [("7", "CANH"), ("6", "CANL"), ("8", "Rs"), ("5", "Vref")])
row(425, 1320, ["CTRL_CANH", "R12", "CAN_TERM", "JP1", "CTRL_CANL"]); conn("J6", 730, 1300)
row(440, 1390, [("CAN_RS", ["R11"], "GND")]); row(560, 1390, ["CAN_RXU", "JP5", "CAN_RX"])
row(80, 1480, ["LIGHTS_TX", "R13", "LIGHTS_B"]); chip("Q1", 330, 1462, 90, [("1", "B")], [("3", "C"), ("2", "E")])
row(560, 1480, ["+5V_L", "R14", "LIGHTS_TX_P"]); conn("J8", 730, 1470)

# ---- steering
block(980, 1075, 950, 510, "Steering (was M4)", "The buffer turns 3.3 V into 5 V for the CL86T's inputs. The driver pulls ALARM_IN and INPOS_IN low.")
allpins("U401", [str(i) for i in range(1, 15)])
BUF = {p: ("OE" if p in ("1", "4", "10", "13") else "A" if p in ("2", "5", "9", "12") else "Y") for p in ("1", "2", "3", "4", "5", "6", "8", "9", "10", "11", "12", "13")}
BUF.update({"7": "GND", "14": "VCC"})
chip("U401", 1140, 1150, 130, [(str(i), BUF[str(i)]) for i in range(1, 8)], [(str(i), BUF[str(i)]) for i in range(14, 7, -1)])
conn("J403", 1560, 1150)
row(1400, 1170, [("+5V_L", ["C401"], "GND")])
row(1040, 1345, [("STEP", ["R401"], "+3V3_B")]); row(1160, 1345, [("ENA", ["R402"], "+3V3_B")]); row(1280, 1345, [("DIR", ["R403"], "+3V3_B")])
row(1480, 1345, ["ALARM_IN", "R405", ("ALARM", ["C402"], "GND")]); row(1720, 1345, [("ALARM_IN", ["R404"], "+3V3_B")])
row(1480, 1440, ["+3V3_B", "R406", "ALARM_LED", "D401", "ALARM_IN"])
row(1040, 1440, ["INPOS_IN", "R408", ("INPOS", ["C403"], "GND")]); row(1280, 1440, [("INPOS_IN", ["R407"], "+3V3_B")])
row(1040, 1540, ["+3V3_B", "R409", "INPOS_LED", "D402", "INPOS_IN"])

# ---- link
block(30, 1605, 1900, 305, "The link: To Outputs (J2), 16-way ribbon", "Odd pins carry the Teensy's signals, even pins the supplies, grounds and safety nets. Both boards' J2 are the same, pin for pin.")
allpins("J2", [str(i) for i in range(1, 17)])
chip("J2", 600, 1672, 150, [(str(i), "") for i in range(1, 17, 2)], [(str(i), "") for i in range(2, 17, 2)])
for i, s in enumerate(["+5V and SUPPLY_SENSE come from the Outputs board; so do BRAKE_CS and BRAKE_FAULT.", "Everything else goes to it.",
                       "Test pins: TP1 on GND, TP2 on +5V. The Teensy's own 3.3 V is on Spare Teensy pins (J21 pin 9)."]):
    text(1000, 1700 + i * 20, s, 12.5)
text(1000, 1768, "0 Ω jumpers inside a net. Elsewhere in this drawing both sides have the first name.", 12.5)
row(1010, 1800, ["+5V", "JP14", "+5V_I", "JP13", "+5V_M"]); row(1400, 1800, ["GND_T", "JP8", "GND", "JP10", "GND_B"])
row(1010, 1866, ["ENA_N", "JP11", "ENA_NJ"]); row(1400, 1866, ["ALARM_IN", "JP12", "ALARM_INJ"])
for r in ("TP1", "TP2"):
    drawn[r] = 1
missing = [r for r in VAL if r not in drawn and not r.startswith("H")]
assert not missing, "not drawn: %s" % missing
H2 = 1935
o.append("</svg>")
s = "\n".join(o).replace('viewBox="0 0 %d %d" width="%d" height="%d"' % (W, H, W, H), 'viewBox="0 0 %d %d" width="%d" height="%d"' % (W, H2, W, H2), 1).replace('<rect width="%d" height="%d"' % (W, H), '<rect width="%d" height="%d"' % (W, H2), 1)
open(os.path.join(DOCS, "circuit.svg"), "w", encoding="utf-8").write(s + "\n")
print("wrote docs/circuit.svg: %d parts, all on the nets the netlist gives" % len(drawn))
