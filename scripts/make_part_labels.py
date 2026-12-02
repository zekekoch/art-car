#!/usr/bin/env python3
"""Parts-bin label designs for the DYMO LabelWriter Duo.

Reads the parts list (control/orders/digikey-parts-owned.csv) and the
human label names (control/orders/labels/label-names.csv), and writes one
PDF per design, sized to the label so it prints 1:1 from the DYMO driver.
Each PDF has one page per part.

    python3 scripts/make_part_labels.py                 # all designs, 30336 labels
    python3 scripts/make_part_labels.py --design A      # one design
    python3 scripts/make_part_labels.py --size 30330    # another label stock
    python3 scripts/make_part_labels.py --preview       # also PNGs + compare.png

Designs (see DESIGNS below):
    A  Value first     big name, then kind + spec, MPN in the footer
    B  Category tab    black tab with the ref-designator letter and TH/SMD
    C  QR reorder      QR to the DigiKey search for the MPN
    D  Bin ID          a short bin code (R-07, U-12) you can sort drawers by
    E  Tape strip      for the D1 tape side (12 mm), long thin strip

Needs reportlab (pip install reportlab). --preview also needs pdftoppm
(poppler) and Pillow.
"""
import argparse
import csv
import os
import shutil
import subprocess
import sys
import tempfile

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib.units import inch, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS_CSV = os.path.join(ROOT, "control", "orders", "digikey-parts-owned.csv")
NAMES_CSV = os.path.join(ROOT, "control", "orders", "labels", "label-names.csv")
OUT_DIR = os.path.join(ROOT, "control", "orders", "labels", "preview")

# Label stock, landscape (width, height). LabelWriter side unless noted.
SIZES = {
    "30336": (2.125 * inch, 1.0 * inch),   # 1" x 2-1/8" multipurpose
    "30330": (2.0 * inch, 0.75 * inch),    # 3/4" x 2" return address
    "11355": (51 * mm, 19 * mm),           # 19 x 51 mm multipurpose
    "30332": (1.0 * inch, 1.0 * inch),     # 1" square
}
TAPE_H = 12 * mm      # D1 tape side, 12 mm tape
MARGIN = 5            # points; the LabelWriter can't print the last ~0.06"


# ---------------------------------------------------------------- fonts
def _register_fonts():
    """Use a TrueType sans with Ω, ¼ and · if one is installed."""
    candidates = [
        ("/System/Library/Fonts/Supplemental/Arial.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("Sans", reg))
            pdfmetrics.registerFont(TTFont("Sans-Bold", bold))
            return "Sans", "Sans-Bold", True
    return "Helvetica", "Helvetica-Bold", False


REG, BOLD, UNICODE_OK = _register_fonts()
MONO = "Courier-Bold"


def clean(s):
    if UNICODE_OK:
        return s
    return s.replace("Ω", "R").replace("¼", "1/4").replace("·", "-")


def fit(text, font, max_w, start, minimum=5.0):
    """Largest size <= start at which text fits in max_w."""
    size = start
    while size > minimum and pdfmetrics.stringWidth(text, font, size) > max_w:
        size -= 0.25
    return size


def wrap(text, font, size, max_w, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if pdfmetrics.stringWidth(trial, font, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while pdfmetrics.stringWidth(lines[-1] + "…", font, size) > max_w and lines[-1]:
            lines[-1] = lines[-1][:-1]
        lines[-1] += "…"
    return lines


def text(c, x, y, s, font, size, color=(0, 0, 0)):
    c.setFillColorRGB(*color)
    c.setFont(font, size)
    c.drawString(x, y, clean(s))


def text_right(c, x, y, s, font, size):
    c.setFillColorRGB(0, 0, 0)
    c.setFont(font, size)
    c.drawRightString(x, y, clean(s))


def pill(c, x_right, y, s, size=6.5, inverse=False):
    """Small rounded tag, right-aligned at x_right, baseline y. Returns width."""
    w = pdfmetrics.stringWidth(s, BOLD, size) + 5
    h = size + 3
    c.setLineWidth(0.8)
    if inverse:
        c.setFillColorRGB(0, 0, 0)
        c.roundRect(x_right - w, y - 2, w, h, 2, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1)
    else:
        c.setStrokeColorRGB(0, 0, 0)
        c.roundRect(x_right - w, y - 2, w, h, 2, stroke=1, fill=0)
        c.setFillColorRGB(0, 0, 0)
    c.setFont(BOLD, size)
    c.drawCentredString(x_right - w / 2, y + 0.3, s)
    c.setFillColorRGB(0, 0, 0)
    return w


# ------------------------------------------------- resistor colour bands
BAND = ["black", "brown", "red", "orange", "yellow", "green", "blue",
        "violet", "grey", "white"]
# Thermal printers are black only, so bands print as a digit key, not colour.
def resistor_digits(name):
    """'10kΩ' -> (1, 0, 3). None if it isn't a plain resistor value."""
    v = name.replace("Ω", "").replace("R", "").strip().lower()
    mult = {"k": 3, "m": 6}.get(v[-1:], 0)
    if mult:
        v = v[:-1]
    try:
        f = float(v)
    except ValueError:
        return None
    if f == 0:
        return None
    exp = mult
    while f >= 100:
        f /= 10
        exp += 1
    while f < 10:
        f *= 10
        exp -= 1
    d = str(int(round(f)))
    return int(d[0]), int(d[1]), exp


def bands_text(name):
    r = resistor_digits(name)
    if not r:
        return None
    return "-".join(BAND[i] for i in r)


# --------------------------------------------------------------- designs
def dk_url(p):
    return "https://www.digikey.com/en/products/result?keywords=" + p["mpn"]


def design_A(c, p, w, h):
    """Value first: big name, then kind + spec, MPN footer."""
    m = MARGIN
    inner = w - 2 * m
    size = fit(p["name"], BOLD, inner, 22)
    text(c, m, h - m - size * 0.78, p["name"], BOLD, size)
    y = h - m - size * 0.78 - 10
    for line in wrap(f'{p["kind"]} · {p["spec"]}', REG, 9, inner, 2):
        text(c, m, y, line, REG, 9)
        y -= 10
    b = bands_text(p["name"]) if p["prefix"] == "R" and p["mount"] == "TH" else None
    if b:
        text(c, m, y, b, REG, 6.5, (0.25, 0.25, 0.25))
    fs = fit(p["mpn"], REG, inner - 24, 6.5)
    text(c, m, m + 1, p["mpn"], REG, fs, (0.25, 0.25, 0.25))
    pill(c, w - m, m + 1, p["mount"])


def design_B(c, p, w, h):
    """Category tab: inverted letter tab on the left, details right."""
    m = MARGIN
    tab = 26
    c.setFillColorRGB(0, 0, 0)
    c.rect(0, 0, m + tab, h, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont(BOLD, 24)
    c.drawCentredString(m + tab / 2, h / 2 - 2, p["prefix"])
    c.setFont(BOLD, 7)
    c.drawCentredString(m + tab / 2, m + 2, p["mount"])
    c.setFillColorRGB(0, 0, 0)
    x = m + tab + 5
    inner = w - x - m
    size = fit(p["name"], BOLD, inner, 15)
    y = h - m - size * 0.8
    text(c, x, y, p["name"], BOLD, size)
    y -= 11
    for line in wrap(p["kind"], REG, 8, inner, 1) + wrap(p["spec"], REG, 8, inner, 1):
        text(c, x, y, line, REG, 8)
        y -= 9.5
    fs = fit(p["mpn"], REG, inner, 6.5)
    text(c, x, m + 1, p["mpn"], REG, fs, (0.25, 0.25, 0.25))


def design_C(c, p, w, h):
    """QR reorder: QR to DigiKey's search for the MPN on the left."""
    m = MARGIN
    q = h - 2 * m + 4          # QR has its own quiet zone; let it eat the margin
    widget = qr.QrCodeWidget(dk_url(p), barLevel="M")
    x0, y0, x1, y1 = widget.getBounds()
    d = Drawing(q, q, transform=[q / (x1 - x0), 0, 0, q / (y1 - y0), 0, 0])
    d.add(widget)
    renderPDF.draw(d, c, m - 3, m - 2)
    x = m + q - 1
    inner = w - x - m
    size = fit(p["name"], BOLD, inner, 13)
    y = h - m - size * 0.8
    text(c, x, y, p["name"], BOLD, size)
    y -= 10
    for line in wrap(f'{p["kind"]} · {p["spec"]}', REG, 7, inner, 3):
        text(c, x, y, line, REG, 7)
        y -= 8
    fs = fit(p["mpn"], REG, inner - 20, 6)
    text(c, x, m + 1, p["mpn"], REG, fs, (0.25, 0.25, 0.25))
    pill(c, w - m, m + 1, p["mount"], size=6)


def design_D(c, p, w, h):
    """Bin ID: a short code you file drawers by, then the part."""
    m = MARGIN
    inner = w - 2 * m
    code = p["bin"]
    cs = 13
    cw = pdfmetrics.stringWidth(code, BOLD, cs) + 6
    c.setFillColorRGB(0, 0, 0)
    c.roundRect(m, h - m - cs - 2, cw, cs + 3, 2, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont(BOLD, cs)
    c.drawString(m + 3, h - m - cs + 1.2, code)
    c.setFillColorRGB(0, 0, 0)
    pill(c, w - m, h - m - cs + 2, p["mount"])
    size = fit(p["name"], BOLD, inner, 14)
    y = h - m - cs - 4 - size * 0.85
    text(c, m, y, p["name"], BOLD, size)
    y -= 10
    for line in wrap(f'{p["kind"]} · {p["spec"]}', REG, 7.5, inner, 1):
        text(c, m, y, line, REG, 7.5)
    fs = fit(p["mpn"] + "  ·  " + p["mfr"], REG, inner, 6.5)
    text(c, m, m + 1, p["mpn"] + "  ·  " + p["mfr"], REG, fs, (0.25, 0.25, 0.25))


def tape_length(p):
    l1 = pdfmetrics.stringWidth(clean(p["name"]), BOLD, 10) + 6 + \
        pdfmetrics.stringWidth(clean(p["spec"]), REG, 8)
    l2 = pdfmetrics.stringWidth(clean(p["kind"] + "  ·  " + p["mpn"]), REG, 6.5)
    return max(l1, l2) + 2 * 3 * mm   # 3 mm leader each end


def design_E(c, p, w, h):
    """Tape strip (D1 12 mm): name + spec on top, kind + MPN under."""
    x = 3 * mm
    text(c, x, h - 4.5 - 7.5, p["name"], BOLD, 10)
    nx = x + pdfmetrics.stringWidth(clean(p["name"]), BOLD, 10) + 6
    text(c, nx, h - 4.5 - 7.5, p["spec"], REG, 8)
    text(c, x, 4.2, p["kind"] + "  ·  " + p["mpn"], REG, 6.5, (0.2, 0.2, 0.2))


DESIGNS = {
    "A": ("Value first", design_A,
          "Line 1: the part's name, as big as fits. Line 2: kind and spec. "
          "Footer: manufacturer part number and TH/SMD. Through-hole resistors "
          "add their band colours."),
    "B": ("Category tab", design_B,
          "Black tab: ref-designator letter (R, C, D, Q, U, J, SW…) and TH/SMD. "
          "Then name, kind, spec, and the MPN in the footer."),
    "C": ("QR reorder", design_C,
          "QR code opens DigiKey's search for the MPN (works for any reseller "
          "part number). Name, kind and spec beside it, MPN and TH/SMD below."),
    "D": ("Bin ID", design_D,
          "A short bin code (letter + number, e.g. R-07) you sort drawers by, "
          "then name, kind and spec, MPN and maker in the footer."),
    "E": ("Tape strip (D1 12 mm)", design_E,
          "For the tape side. One strip: name and spec in bold, kind and MPN "
          "underneath. Length grows with the text."),
}


# ------------------------------------------------------------------ data
def load_parts(only=None):
    parts_by_mpn = {}
    with open(PARTS_CSV, newline="") as f:
        for r in csv.DictReader(f):
            parts_by_mpn.setdefault(r["Manufacturer Part Number"], r)
    out = []
    with open(NAMES_CSV, newline="") as f:
        for r in csv.DictReader(f):
            mpn = r["Manufacturer Part Number"]
            src = parts_by_mpn.get(mpn, {})
            out.append({
                "mpn": mpn,
                "dk": src.get("DigiKey Part Number", ""),
                "mfr": nice_mfr(src.get("Manufacturer", "")),
                "name": r["Label Name"],
                "kind": r["Kind"],
                "spec": r["Spec"],
                "mount": r["Mount"],
                "prefix": r["Prefix"],
                "bin": r.get("Bin") or r["Prefix"],
            })
    if only:
        out = [p for p in out if p["mount"] == only]
    return out


MFR = {"YAGEO": "Yageo", "ONSEMI": "onsemi", "TEXAS INSTRUMENTS": "TI",
       "Texas Instruments": "TI", "Microchip Technology": "Microchip",
       "MICROCHIP TECHNOLOGY": "Microchip", "MOLEX, LLC": "Molex",
       "IO AUDIO TECHNOLOGIES": "IO Audio"}


def nice_mfr(m):
    return MFR.get(m, m.title() if m.isupper() else m)


# ---------------------------------------------------------------- output
def render(design, parts, size_name, out_dir):
    title, fn, _ = DESIGNS[design]
    path = os.path.join(out_dir, f"design-{design}.pdf")
    c = canvas.Canvas(path)
    c.setTitle(f"Parts labels, design {design}: {title}")
    for p in parts:
        if design == "E":
            w, h = tape_length(p), TAPE_H
        else:
            w, h = SIZES[size_name]
        c.setPageSize((w, h))
        fn(c, p, w, h)
        c.showPage()
    c.save()
    return path


def previews(pdfs, parts, size_name, out_dir):
    from PIL import Image, ImageDraw, ImageFont
    dpi = 300
    tmp = tempfile.mkdtemp()
    font_path = next((f for f in [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
        if os.path.exists(f)), None)
    bold_path = next((f for f in [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if os.path.exists(f)), None)
    fT = ImageFont.truetype(bold_path, 54) if bold_path else ImageFont.load_default()
    fS = ImageFont.truetype(font_path, 34) if font_path else ImageFont.load_default()
    rows = []
    for design, pdf in pdfs:
        prefix = os.path.join(tmp, design)
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, prefix], check=True)
        imgs = [Image.open(os.path.join(tmp, f)).convert("RGB")
                for f in sorted(os.listdir(tmp)) if f.startswith(design + "-")]
        # one strip per design next to the PDF, for a quick look
        pad = 24
        strip_w = sum(i.width for i in imgs) + pad * (len(imgs) + 1)
        strip_h = max(i.height for i in imgs) + 2 * pad
        strip = Image.new("RGB", (strip_w, strip_h), (226, 226, 222))
        x = pad
        for im in imgs:
            framed = Image.new("RGB", (im.width + 4, im.height + 4), (150, 150, 150))
            framed.paste(im, (2, 2))
            strip.paste(framed, (x, pad + (strip_h - 2 * pad - im.height) // 2))
            x += im.width + pad
        strip.save(os.path.join(out_dir, f"design-{design}.png"))
        rows.append((design, imgs))
    # comparison sheet: one row per design
    pad, head = 40, 150
    cols = len(parts)
    cell_w = max(im.width for _, imgs in rows for im in imgs) + pad
    cell_h = max(im.height for _, imgs in rows for im in imgs) + pad
    W = pad + cols * cell_w
    H = sum(head + cell_h for _ in rows) + pad
    sheet = Image.new("RGB", (W, H), (240, 240, 236))
    dr = ImageDraw.Draw(sheet)
    y = pad // 2
    for design, imgs in rows:
        title, _, scheme = DESIGNS[design]
        dr.text((pad, y + 10), f"{design}  {title}", font=fT, fill=(0, 0, 0))
        dr.text((pad, y + 80), scheme, font=fS, fill=(70, 70, 70))
        y += head
        for i, im in enumerate(imgs):
            x = pad + i * cell_w
            dr.rectangle([x - 2, y - 2, x + im.width + 1, y + im.height + 1],
                         outline=(150, 150, 150), width=2)
            sheet.paste(im, (x, y))
        y += cell_h
    sheet.save(os.path.join(out_dir, "compare.png"))
    shutil.rmtree(tmp)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--design", choices=sorted(DESIGNS), action="append",
                    help="design letter (repeatable); default all")
    ap.add_argument("--size", choices=sorted(SIZES), default="30336",
                    help="LabelWriter stock for designs A-D (default 30336)")
    ap.add_argument("--mount", choices=["TH", "SMD"], help="only TH or SMD parts")
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--preview", action="store_true",
                    help="also write PNG strips and compare.png")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    parts = load_parts(a.mount)
    if not parts:
        sys.exit("no parts in " + NAMES_CSV)
    pdfs = [(d, render(d, parts, a.size, a.out)) for d in (a.design or sorted(DESIGNS))]
    for d, p in pdfs:
        print(p)
    if a.preview:
        previews(pdfs, parts, a.size, a.out)
        print(os.path.join(a.out, "compare.png"))


if __name__ == "__main__":
    main()
