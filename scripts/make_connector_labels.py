#!/usr/bin/env python3
"""Stick-on connector labels for the drive boards, on 1/2" D1 tape
(the tape side of the DYMO LabelWriter Duo).

One strip of tape for the whole board, cut at the ticks. Each connector
gets two pieces:

    pins   the pin names across the tape, one per 2.54 mm of its length,
           the header's real pitch, in the order the pins run on the board
           seen from the plain side. Turn the piece so the names read
           upright (its left end up) and stick it beside the header.
    name   the connector's name (what it goes to) and its reference.

    uv run --with reportlab scripts/make_connector_labels.py            # M3 one-board; --board m4, m5 or m5b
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
    },
}

# Pin pitch of a connector that is not a Molex SL header, by reference.
PITCH_OF = {"J32": 3.5 * mm, "J33": 3.5 * mm}


def pitch(ref):
    return PITCH_OF.get(ref.split()[0], PITCH)


def name_size(name):
    return P.fit(name, P.BOLD, 40 * mm, NAME_PT, 7)


def name_len(name, ref):
    return max(P.width(name, P.BOLD, name_size(name)),
               P.width(ref, P.BOLD, REF_PT)) + 2 * P.TAPE_LEAD


def pins_len(pins, ref=""):
    return len(pins) * pitch(ref) + 2 * P.TAPE_LEAD


def strip(c, conns, h):
    """All the pieces end to end on one length of tape, a cut tick between."""
    x = 0
    P.tape_ticks(c, P.TAPE_LEAD / 2, h)
    for ref, name, pins, _ in conns:
        # pin piece: names read across the tape, first row at the left end,
        # so with that end turned to the top they read upright
        for i, pin in enumerate(pins):
            xc = x + P.TAPE_LEAD + (i + 0.5) * pitch(ref)
            size = P.fit(pin, P.BOLD, PRINT_H, PIN_PT, 4)
            c.saveState()
            c.translate(xc + size * 0.36, (h - PRINT_H) / 2)
            c.rotate(90)
            P.draw(c, 0, 0, pin, P.BOLD, size)
            c.restoreState()
        x += pins_len(pins, ref)
        P.tape_ticks(c, x, h)
        # name piece, along the tape
        size = name_size(name)
        cx = x + name_len(name, ref) / 2
        y = (h + size * 0.72 + REF_PT + 1.5) / 2 - size * 0.72
        P.draw(c, cx, y, name, P.BOLD, size, align="centre")
        P.draw(c, cx, y - REF_PT - 1.5, ref, P.BOLD, REF_PT, align="centre")
        x += name_len(name, ref)
        P.tape_ticks(c, x, h)


def render(board, path):
    b = BOARDS[board]
    conns = b["connectors"]
    w = sum(pins_len(p, r) + name_len(n, r) for r, n, p, _ in conns)
    c = canvas.Canvas(path)
    c.setTitle("Connector labels: " + b["title"])
    P.page(c, w, P.TAPE_H)
    strip(c, conns, P.TAPE_H)
    c.showPage()
    c.save()
    print(path, len(conns), "connectors on one strip, %.0f mm" % (w / mm))
    for ref, name, pins, note in conns:
        print(f"  {ref}  {name:<11} {' '.join(pins)}" + (f"   ({note})" if note else ""))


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
