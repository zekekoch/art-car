#!/usr/bin/env python3
"""Stick-on connector labels for the drive boards, on 1/2" D1 tape
(the tape side of the DYMO LabelWriter Duo).

One strip of tape for the whole board, cut at the ticks. Each connector gets
one piece the size of the back of its housing: its name and reference across
the top, and under it the pin names reading upward, one per pin at the pins'
real pitch, pin 1 at the right: the label goes on the flat back of the housing.

    uv run --with reportlab scripts/make_connector_labels.py            # M3 one-board; --board m4, m5, m5b, outputs or logic
    uv run --with reportlab --with pymupdf --with pillow \
        scripts/make_connector_labels.py --review                      # + review PNG

Print at 100% (no "scale to fit"), or the names won't land on the pins.
Output: <board>/docs/connector-labels.pdf, turned for the printer the same
way as the SMD tape labels (make_part_labels.py).
"""
import argparse
import os
import sys

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_part_labels as P  # noqa: E402  fonts, margins and page turning

ROOT = P.ROOT
PITCH = 2.54 * mm          # Molex SL
PRINT_H = 8.5 * mm         # what the Duo prints across 1/2" tape
PIN_PT = 6.2               # pin-name size; a row is 7.2 pt
NAME_PT = 13
REF_PT = 6

# Pins are top to bottom with the piece turned upright. The note says how
# the piece sits on the board when the header isn't vertical.
BOARDS = {
    "m3": {
        "title": "M3 Sevcon one-board rev B",
        "out": "control/pcb/drive-sevcon-m3-revB/docs",
        "connectors": [
            # J60: pin 1 (GND) at the bottom, so pin 8 is the top row
            ("J60", "M1 Core", ["5V", "3V3", "FS1", "REV", "FWD", "SCL", "SDA", "GND"], ""),
            ("J62", "M2 Safe", ["GND", "SAFE"],
             "top edge: stick it as printed, names reading upward, GND on the left"),
            ("J63", "SevCon Sw", ["FS1", "FRTN", "REV", "NC", "FWD"], ""),
            ("J64", "SevCon Thr", ["THR", "B-", "B-", "CANL", "CANH"], ""),
            ("J61", "M1 CAN", ["CTX", "CRX"], "optional"),
            ("J65", "Spare In", ["SPIN", "GND"], "optional"),
            ("J66", "Spare Out", ["SPB", "SPA"], "optional"),
        ],
    },
    "m4": {
        "title": "M4 Steering rev A",
        "out": "control/pcb/drive-steering-m4/docs",
        "connectors": [
            # J20 is two 5-pin headers in line with a 5.3 mm step between them, so each half gets its own piece.
            # Pin 1 (STEP) is at the top.
            ("J20 1-5", "Core 1-5", ["STEP", "DIR", "ENA", "ALARM", "INPOS"], "upper half"),
            ("J20 6-10", "Core 6-10", ["5V", "GND", "3V3", "POT", "3V3S"], "lower half"),
            # J3: pin 1 (+5V_DRV) at the top
            ("J3", "CL86T", ["5VD", "PUL-", "DIR-", "ENA-", "ALM", "PEND", "GND"], ""),
            # J4: pin 1 (+3V3_SENS) at the bottom, so pin 3 is the top row
            ("J4", "Angle Pot", ["GND", "WIPER", "3V3S"], ""),
        ],
    },
    "m5": {
        "title": "M5 Brake rev A",
        "out": "control/pcb/drive-brake-m5/docs",
        "connectors": [
            # J32: WAGO, poles 3.5 mm apart; pole 2 (PGND) is the upper one, VM the lower
            ("J32", "Core Power", ["PGND", "VM"], "WAGO, 3.5 mm pitch"),
            # J30 is a 4-pin and a 3-pin header in line with a 5.3 mm step between them, so each half gets its
            # own piece. Pin 1 (+5V) is at the top.
            ("J30 1-4", "Core 1-4", ["5V", "CS", "POT", "PWM"], "upper half"),
            ("J30 5-7", "Core 5-7", ["DIR", "FAULT", "3V3S"], "lower half"),
            # J31: pin 1 (APPLY) at the bottom, so pin 3 is the top row
            ("J31", "M2 Safety", ["GND", "NEUT", "APPLY"], ""),
            # J33: WAGO; pole 1 (BRAKE_M+) is the upper one
            ("J33", "Actuator Motor", ["M+", "M-"], "WAGO, 3.5 mm pitch"),
            # J34: pin 1 (+3V3_SENS) at the top
            ("J34", "Actuator Pot", ["3V3S", "WIPER", "GND"], ""),
        ],
    },
    "m5b": {
        "title": "M5 Brake rev B",
        "out": "control/pcb/drive-brake-m5-revB/docs",
        "connectors": [
            # the same connectors and pin order as rev A, except J34, which lies along the bottom edge
            ("J32", "Core Power", ["PGND", "VM"], "WAGO, 3.5 mm pitch"),
            ("J30 1-4", "Core 1-4", ["5V", "CS", "POT", "PWM"], "upper half"),
            ("J30 5-7", "Core 5-7", ["DIR", "FAULT", "3V3S"], "lower half"),
            ("J31", "M2 Safety", ["GND", "NEUT", "APPLY"], ""),
            ("J33", "Actuator Motor", ["M+", "M-"], "WAGO, 3.5 mm pitch"),
            # J34 runs left to right: pin 1 (+3V3_SENS) at the left. Turn the label a quarter turn clockwise.
            ("J34", "Actuator Pot", ["3V3S", "WIPER", "GNDS"], "pin 1 at the left"),
        ],
        # the lists above run top to bottom on the board; these two have pin 1 at the bottom
        "pin1_last": ["J32", "J31"],
        "short": {"J32": "Power", "J30 1-4": "Core", "J30 5-7": "Core", "J31": "Safety", "J33": "Motor", "J34": "Pot"},
    },
    "outputs": {
        "title": "Outputs board rev A",
        "out": "control/pcb/drive-outputs-revA/docs",
        "connectors": [
            # pin 1 first. Power in (J1) and To actuator motor (J533) are Mini-Fit Jr. with different pin counts and
            # To Logic (J2) is a ribbon: none of them needs a label
            ("J363", "SevCon Sig", ["THR", "REV", "FS1", "FRTN", "FWD"], ""),
            ("J364", "SevCon B-", ["B-", "B- ES"], "pin 1 to the B- terminal, pin 2 from the e-stop"),
            ("J366", "Spare Out", ["SPA", "SPB"], "optional"),
        ],
        "pin1_last": [],
        "short": {"J363": "Sevcon", "J364": "B-", "J366": "SP"},
    },
    "logic": {
        "title": "Logic board rev A",
        "out": "control/pcb/drive-logic-revA/docs",
        "connectors": [
            # pin 1 first. To Outputs (J2) is a ribbon and AVR ISP (J243) takes the programmer's own plug
            ("J6", "Control Box", ["5V", "GND", "CANH", "CANL"], ""),
            ("J8", "Lights", ["TX+", "TX-"], ""),
            ("J16", "Angle Pot", ["3V3S", "WIPER", "GND"], ""),
            ("J17", "Actuator Pot", ["3V3S", "WIPER", "GND"], ""),
            ("J209", "E-stop 2", ["LPB", "LPC"], ""),
            ("J207", "Neutral Sw", ["LPA", "LPB", "NEUT"], ""),
            ("J403", "CL86T", ["PUL+", "PUL-", "DIR+", "DIR-", "ENA+", "ENA-", "PEND+", "PEND-", "ALM+", "ALM-"], ""),
        ],
        "pin1_last": [],
        "short": {"J6": "Control", "J8": "Lt", "J16": "Angle", "J17": "Act", "J209": "ES", "J207": "Neut", "J403": "CL86T"},
    },
}

# Pin pitch of a connector that is not a Molex SL header, by reference.
PITCH_OF = {"J32": 3.5 * mm, "J33": 3.5 * mm}


def pitch(ref):
    return PITCH_OF.get(ref.split()[0], PITCH)


# ---- block labels (Zeke, 16 December 2026) ----------------------------------------------------------------
# One piece per connector, the size of the back of its housing: the name and reference on one line across the
# top, the pin names below it reading upward, one per pin, pin 1 at the right (the label goes on the flat back of the housing). The piece is as tall as the tape
# (12 mm) and as wide as the housing: a Molex SL housing is about 2 mm wider than its pins (a 4-pin measures
# about 1/2 in, a 3-pin 3/8 in). The Duo prints 8.5 mm across the tape, so that is all the height there is.
WALL = 1.0 * mm            # housing wall each side of the pins
NAME_ROW = 2.5 * mm        # height kept for the name line
NAME_MAX, NAME_MIN = 6.5, 5.0
PIN_MIN = 4.5


def wall(ref):
    # a WAGO block has no housing to match, so its piece gets room for the name
    return 2.5 * mm if ref.split()[0] in PITCH_OF else WALL


def block_w(pins, ref):
    return len(pins) * pitch(ref) + 2 * wall(ref)


def block_text(b, ref, name):
    return "%s %s" % (b.get("short", {}).get(ref, name), ref.split()[0])


def as_stuck(b, ref, pins):
    """Left to right as read on the flat back of the housing: pin 1 at the right (Zeke, 16 December 2026)."""
    return pins if ref.split()[0] in b.get("pin1_last", ()) else pins[::-1]


def strip(c, b, h):
    """One block per connector, end to end on one length of tape, a cut tick between. Returns the warnings."""
    warn = []
    x = P.TAPE_LEAD
    top = (h + PRINT_H) / 2
    bottom = (h - PRINT_H) / 2
    P.tape_ticks(c, x, h)
    for ref, name, pins, _ in b["connectors"]:
        pins = as_stuck(b, ref, pins)
        w = block_w(pins, ref)
        text = block_text(b, ref, name)
        size = P.fit(text, P.BOLD, w - 0.8 * mm, NAME_MAX, 3)
        if size < NAME_MIN:
            warn.append("%s: name '%s' is %.1f pt; give it a shorter name in 'short'" % (ref, text, size))
        P.draw(c, x + w / 2, top - size * 0.74, text, P.BOLD, size, align="centre")
        room = PRINT_H - NAME_ROW
        for i, pin in enumerate(pins):
            xc = x + wall(ref) + (i + 0.5) * pitch(ref)
            ps = P.fit(pin, P.BOLD, room, PIN_PT, 3)
            if ps < PIN_MIN:
                warn.append("%s: pin name '%s' is %.1f pt; shorten it" % (ref, pin, ps))
            c.saveState()
            c.translate(xc + ps * 0.36, bottom)
            c.rotate(90)
            P.draw(c, 0, 0, pin, P.BOLD, ps)
            c.restoreState()
        x += w
        P.tape_ticks(c, x, h)
    return warn


def render(board, path):
    b = BOARDS[board]
    conns = b["connectors"]
    w = sum(block_w(p, r) for r, n, p, _ in conns) + 2 * P.TAPE_LEAD
    c = canvas.Canvas(path)
    c.setTitle("Connector labels: " + b["title"])
    P.page(c, w, P.TAPE_H)
    warn = strip(c, b, P.TAPE_H)
    c.showPage()
    c.save()
    print(path, len(conns), "connectors on one strip, %.0f mm" % (w / mm))
    if "pin1_last" not in b:
        print("  NOTE: which end of each connector is pin 1 is not recorded for this board; pins are in listed order")
    for ref, name, pins, note in conns:
        pins = as_stuck(b, ref, pins)
        print(f"  {block_text(b, ref, name):<12} {block_w(pins, ref) / mm:5.1f} mm  {' '.join(pins)}")
    for m in warn:
        print("  WARNING", m)


def review(pdf, path, dpi=300):
    """All the labels on one sheet, as read, to check before printing."""
    import pymupdf as fitz
    from PIL import Image
    imgs = []
    for pg in fitz.open(pdf):
        pm = pg.get_pixmap(dpi=dpi)
        im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
        imgs.append(im.rotate(-P.ROTATE, expand=True) if P.ROTATE else im)
    imgs[0].save(path)
    print(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--board", default="m3", choices=sorted(BOARDS))
    ap.add_argument("--rotate", type=int, choices=(0, 90, 270),
                    help="override the page turn (default as the parts labels)")
    ap.add_argument("--review", action="store_true", help="also write a review PNG")
    a = ap.parse_args()
    if a.rotate is not None:
        P.ROTATE = a.rotate
    out = os.path.join(ROOT, BOARDS[a.board]["out"])
    pdf = os.path.join(out, "connector-labels.pdf")
    render(a.board, pdf)
    if a.review:
        review(pdf, os.path.join(out, "connector-labels-review.png"))
