#!/usr/bin/env python3
"""Parts labels for the DYMO LabelWriter Duo.

Two layouts, both from control/orders/labels/label-names.csv:

    A  label side, 30347 (1" x 1-1/2"), for the cups in the Stanley cases:
       name big at the top, kind and spec under it, dk: part number at the
       bottom. Every name is capped at the size "SL header 5-pin" prints
       at, so the labels match.
    T  tape side, 1/2" D1 tape, for the small WENTAI SMD boxes: three
       centred lines (name, package and rating, dk: part number) on a
       fixed-length strip with trim marks at each end.

    python3 scripts/make_part_labels.py --sample      # sample parts + compare.png
    python3 scripts/make_part_labels.py               # every part, print files
                                                      # + contact sheets to review

Print files go to control/orders/labels/print/: labels-TH.pdf (through-hole
and off-board parts, design A) and tape-SMD.pdf (SMD parts, design T). Each
PDF page is one label at its real size. Needs reportlab; the PNG previews
also need pdftoppm (poppler) and Pillow.
"""
import argparse
import csv
import os
import shutil
import subprocess
import tempfile

from reportlab.lib.units import inch, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABELS = os.path.join(ROOT, "control", "orders", "labels")
NAMES_CSV = os.path.join(LABELS, "label-names.csv")

LABEL = (1.5 * inch, 1.0 * inch)     # 30347, landscape
MARGIN = 4                           # pt; the LabelWriter can't print the last ~0.06"
TAPE_H = 12 * mm                     # 1/2" D1 tape
TAPE_TEXT_W = 22 * mm                # fits a small WENTAI lid
TAPE_LEAD = 2 * mm                   # blank tape outside the trim marks
CAP_NAME = "SL header 5-pin"         # no name prints bigger than this one

SAMPLE = ["CFR-25JB-52-10K", "2N3904BU", "ATTINY84A-PU", "0705430004",
          "IO-XLR4-F-BH", "SN65HVD230DR", "RC1206FR-0710KL"]


# ---------------------------------------------------------------- fonts
def _register_fonts():
    """A TrueType sans with Ω, µ, ¼ and · if one is installed."""
    for reg, bold in [
        ("/System/Library/Fonts/Supplemental/Arial.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]:
        if os.path.exists(reg) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("Sans", reg))
            pdfmetrics.registerFont(TTFont("Sans-Bold", bold))
            return "Sans", "Sans-Bold", True
    return "Helvetica", "Helvetica-Bold", False


REG, BOLD, UNICODE_OK = _register_fonts()


def clean(s):
    if UNICODE_OK:
        return s
    for a, b in (("Ω", "R"), ("µ", "u"), ("¼", "1/4"), ("½", "1/2"),
                 ("¾", "3/4"), ("·", "-"), ("×", "x"), ("°", "")):
        s = s.replace(a, b)
    return s


def width(s, font, size):
    return pdfmetrics.stringWidth(clean(s), font, size)


def fit(s, font, max_w, start, minimum=4.5):
    size = start
    while size > minimum and width(s, font, size) > max_w:
        size -= 0.25
    return size


def wrap(s, font, size, max_w, max_lines):
    lines, cur = [], ""
    for w in s.split():
        trial = (cur + " " + w).strip()
        if width(trial, font, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and width(lines[-1] + "…", font, size) > max_w:
            lines[-1] = lines[-1][:-1]
        lines[-1] += "…"
    return lines


def wrap_chunks(s, font, size, max_w, max_lines):
    """Wrap 'a · b · c' at the dots first, so no line starts or ends with one."""
    lines = []
    for chunk in s.split(" · "):
        trial = (lines[-1] + " · " + chunk) if lines else chunk
        if lines and width(trial, font, size) <= max_w:
            lines[-1] = trial
        else:
            lines.extend(wrap(chunk, font, size, max_w, max_lines))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip("…") + "…"
    return lines


def draw(c, x, y, s, font, size, grey=0.0, align="left"):
    c.setFillColorRGB(grey, grey, grey)
    c.setFont(font, size)
    {"left": c.drawString, "centre": c.drawCentredString}[align](x, y, clean(s))


# --------------------------------------------- resistor band reminder
BAND = ["black", "brown", "red", "orange", "yellow", "green", "blue",
        "violet", "grey", "white"]


def bands(name):
    """'10kΩ' -> 'brown-black-orange' (thermal print is black, so words)."""
    v = name.replace("Ω", "").strip()
    exp = {"k": 3, "M": 6}.get(v[-1:], 0)
    v = v[:-1] if exp else v
    try:
        f = float(v)
    except ValueError:
        return None
    if f <= 0:
        return None
    while f >= 100:
        f, exp = f / 10, exp + 1
    while f < 10:
        f, exp = f * 10, exp - 1
    d = str(int(round(f)))
    return "-".join(BAND[i] for i in (int(d[0]), int(d[1]), exp))


def dk(p):
    return "dk:" + p["dk"]


# --------------------------------------------------------------- designs
def design_A(c, p, w, h):
    """Label: name big, kind + spec, dk: number at the bottom."""
    m = MARGIN
    inner = w - 2 * m
    cap = fit(CAP_NAME, BOLD, inner, 30)
    size = fit(p["name"], BOLD, inner, cap, 8)
    y = h - m - cap * 0.75          # same baseline on every label
    draw(c, m, y, p["name"], BOLD, size)
    y -= 10
    body = 7.5
    for line in wrap_chunks(f'{p["kind"]} · {p["spec"]}' if p["spec"] else p["kind"],
                            REG, body, inner, 3):
        draw(c, m, y, line, REG, body)
        y -= body + 1
    b = bands(p["name"]) if p["prefix"] == "R" and "axial" in p["spec"] else None
    if b and y > m + 9:
        draw(c, m, y, b, REG, 6, 0.25)
    draw(c, m, m + 1, dk(p), REG, fit(dk(p), REG, inner, 6.5), 0.2)


def tape_text_w(p):
    """22 mm unless a line won't fit even at the smallest size; then longer."""
    need = max(width(p["name"], BOLD, 5), width(p["spec"], REG, 4.5),
               width(dk(p), REG, 4.5)) + 1
    return max(TAPE_TEXT_W, need)


def tape_len(p):
    return tape_text_w(p) + 2 * TAPE_LEAD


def design_T(c, p, w, h):
    """Tape: three centred lines, trim marks at the ends of the text block."""
    cx, tw = w / 2, tape_text_w(p)
    c.setLineWidth(0.5)
    c.setStrokeColorRGB(0, 0, 0)
    for x in (TAPE_LEAD, w - TAPE_LEAD):
        c.line(x, h - 2.5, x, h - 0.5)
        c.line(x, 0.5, x, 2.5)
    line2 = p["spec"]
    if p["kind"] and p["prefix"] not in ("R", "C"):
        both = f'{p["spec"]} · {p["kind"]}' if p["spec"] else p["kind"]
        if width(both, REG, 5.25) <= tw:
            line2 = both
    s1 = fit(p["name"], BOLD, tw, 8.5, 5)
    s2 = fit(line2, REG, tw, 6.5, 4.5)
    s3 = fit(dk(p), REG, tw, 6, 4.5)
    block = s1 + s2 + s3 + 3
    y = (h + block) / 2 - s1 * 0.8
    draw(c, cx, y, p["name"], BOLD, s1, align="centre")
    y -= s2 + 1.5
    draw(c, cx, y, line2, REG, s2, align="centre")
    y -= s3 + 1.5
    draw(c, cx, y, dk(p), REG, s3, 0.15, align="centre")


DESIGNS = {
    "A": ("Label (30347) for the Stanley cups", design_A, lambda p: LABEL),
    "T": ("1/2 in tape for the SMD boxes, trim at the ticks", design_T,
          lambda p: (tape_len(p), TAPE_H)),
}


# ------------------------------------------------------------------ data
def load(mpns=None):
    out = []
    with open(NAMES_CSV, newline="") as f:
        for r in csv.DictReader(f):
            out.append({"dk": r["DigiKey Part Number"],
                        "mpn": r["Manufacturer Part Number"],
                        "name": r["Label Name"], "kind": r["Kind"],
                        "spec": r["Spec"], "mount": r["Mount"],
                        "prefix": r["Prefix"]})
    if mpns:
        by = {p["mpn"]: p for p in out}
        out = [by[m] for m in mpns]
    return out


# ---------------------------------------------------------------- output
def render(design, parts, path):
    title, fn, size = DESIGNS[design]
    c = canvas.Canvas(path)
    c.setTitle(f"Parts labels: {title}")
    for p in parts:
        w, h = size(p)
        c.setPageSize((w, h))
        fn(c, p, w, h)
        c.showPage()
    c.save()
    print(path, len(parts), "labels")


def pages(pdf, tmp, tag, dpi=300):
    from PIL import Image
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf,
                    os.path.join(tmp, tag)], check=True)
    files = sorted((f for f in os.listdir(tmp) if f.startswith(tag + "-")),
                   key=lambda f: int(f.rsplit("-", 1)[1].split(".")[0]))
    return [Image.open(os.path.join(tmp, f)).convert("RGB") for f in files]


def sheet(imgs, cols, path, title=None, scale=1.0):
    """Tile label images on a grey sheet, each framed like label stock."""
    from PIL import Image, ImageDraw, ImageFont
    if scale != 1.0:
        imgs = [i.resize((int(i.width * scale), int(i.height * scale)),
                         Image.LANCZOS) for i in imgs]
    pad = max(10, int(30 * scale))
    cw = max(i.width for i in imgs) + pad
    ch = max(i.height for i in imgs) + pad
    head = int(90 * scale) if title else 0
    rows = (len(imgs) + cols - 1) // cols
    out = Image.new("RGB", (pad + cols * cw, head + pad + rows * ch), (232, 232, 228))
    d = ImageDraw.Draw(out)
    if title:
        fp = next((f for f in [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
            if os.path.exists(f)), None)
        font = ImageFont.truetype(fp, int(46 * scale)) if fp else None
        d.text((pad, pad // 2), title, font=font, fill=(0, 0, 0))
    for n, im in enumerate(imgs):
        x = pad + (n % cols) * cw
        y = head + pad + (n // cols) * ch
        d.rectangle([x - 2, y - 2, x + im.width + 1, y + im.height + 1],
                    outline=(150, 150, 150), width=2)
        out.paste(im, (x, y))
    out.save(path)
    print(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sample", action="store_true",
                    help="only the sample parts; writes preview/ and compare.png")
    ap.add_argument("--no-png", action="store_true", help="skip PNG previews")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    try:
        sub = "preview" if a.sample else "print"
        out = os.path.join(LABELS, sub)
        os.makedirs(out, exist_ok=True)
        parts = load(SAMPLE if a.sample else None)
        th = [p for p in parts if p["mount"] != "SMD"]
        smd = [p for p in parts if p["mount"] == "SMD"]
        fa = os.path.join(out, "design-A.pdf" if a.sample else "labels-TH.pdf")
        ft = os.path.join(out, "design-T.pdf" if a.sample else "tape-SMD.pdf")
        render("A", th, fa)
        render("T", smd, ft)
        if a.no_png:
            return
        ia, it = pages(fa, tmp, "a"), pages(ft, tmp, "t")
        if a.sample:
            sheet(ia, len(ia), os.path.join(out, "design-A.png"))
            sheet(it, len(it), os.path.join(out, "design-T.png"))
            sheet(ia + it, len(ia), os.path.join(out, "compare.png"),
                  "A on 30347 labels (Stanley cups)  ·  T on 1/2 in tape (SMD boxes)")
        else:
            sheet(ia, 8, os.path.join(out, "review-labels-TH.png"),
                  f"Labels, through-hole and off-board: {len(th)}", scale=0.5)
            sheet(it, 8, os.path.join(out, "review-tape-SMD.png"),
                  f"Tape, SMD: {len(smd)}", scale=0.6)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
