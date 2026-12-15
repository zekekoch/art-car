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

    python3 scripts/make_part_labels.py --sample         # sample parts + compare.png
    python3 scripts/make_part_labels.py                  # every part
    python3 scripts/make_part_labels.py --month 2026-11  # parts from that month's orders
    python3 scripts/make_part_labels.py --month 2026-11 --test   # one of each, to test

Print files go to control/orders/labels/print/:
    labels-TH[-month].pdf   through-hole and off-board parts, design A, one
                            label per page at real size
    tape-SMD[-month].pdf    SMD parts, design T, laid end to end in long
                            strips (one strip per page, --per-strip labels
                            each) with cut marks between labels, so the
                            tape's leader is spent once per strip, not
                            once per label
    test-TH-rotate.pdf, test-SMD-rotate.pdf   with --test: one label of
                            each kind on two pages, turned each way on a
                            portrait page; print both, keep the --rotate
                            (page 1 = 90, page 2 = 270) that came out upright
Needs reportlab; the PNG previews also need pdftoppm (poppler) and Pillow.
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
OWNED_CSV = os.path.join(ROOT, "control", "orders", "digikey-parts-owned.csv")

LABEL = (1.5 * inch, 1.0 * inch)     # 30347, landscape
# Blank edges of the 30347 label as read, in pt. The DYMO driver only sends
# the label's imageable area (4.08-69.12 x 4.32-91.68 pt of the 72 x 108
# portrait page), so about 16 pt at the right-hand end never prints; these
# are that area turned to reading direction (--rotate 90), plus ~0.7 pt.
MARGIN_L, MARGIN_R = 5, 17
MARGIN_T, MARGIN_B = 5, 4
TAPE_H = 12 * mm                     # 1/2" D1 tape
TAPE_TEXT_W = 22 * mm                # fits a small WENTAI lid
TAPE_LEAD = 2 * mm                   # blank tape outside the trim marks
CAP_NAME = "SL header 5-pin"         # no name prints bigger than this one
PER_STRIP = 8                        # SMD labels per tape strip (default)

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
    {"left": c.drawString, "centre": c.drawCentredString,
     "right": c.drawRightString}[align](x, y, clean(s))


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
    m = MARGIN_L
    inner = w - MARGIN_L - MARGIN_R
    cap = fit(CAP_NAME, BOLD, inner, 30)
    size = fit(p["name"], BOLD, inner, cap, 6)
    y = h - MARGIN_T - cap * 0.75   # same baseline on every label
    draw(c, m, y, p["name"], BOLD, size)
    y -= 10
    body = 7.5
    for line in wrap_chunks(f'{p["kind"]} · {p["spec"]}' if p["spec"] else p["kind"],
                            REG, body, inner, 3):
        draw(c, m, y, line, REG, body)
        y -= body + 1
    b = bands(p["name"]) if p["prefix"] == "R" and "axial" in p["spec"] else None
    if b and y > MARGIN_B + 9:
        draw(c, m, y, b, REG, body)
    draw(c, m, MARGIN_B + 1, dk(p), REG, fit(dk(p), REG, inner, 6.5), 0.2)


def tape_text_w(p):
    """22 mm unless a line won't fit even at the smallest size; then longer."""
    need = max(width(p["name"], BOLD, 5), width(p["spec"], BOLD, 4.5),
               width(dk(p), BOLD, 4.5)) + 1
    return max(TAPE_TEXT_W, need)


def tape_len(p):
    return tape_text_w(p) + 2 * TAPE_LEAD


def tape_ticks(c, x, h):
    """Cut/trim mark: short ticks at the top and bottom edge of the tape."""
    c.setLineWidth(0.5)
    c.setStrokeColorRGB(0, 0, 0)
    c.line(x, h - 3, x, h - 0.5)
    c.line(x, 0.5, x, 3)


def tape_text(c, p, x0, h):
    """The three centred lines of one SMD label, its segment starting at x0."""
    tw = tape_text_w(p)
    cx = x0 + tape_len(p) / 2
    line2 = p["spec"]
    if p["kind"] and p["prefix"] not in ("R", "C"):
        both = f'{p["spec"]} · {p["kind"]}' if p["spec"] else p["kind"]
        if width(both, BOLD, 5.25) <= tw:
            line2 = both
    s1 = fit(p["name"], BOLD, tw, 8.5, 5)
    # all bold and solid black: thin or grey strokes print faint on tape
    s2 = fit(line2, BOLD, tw, 6.5, 4.5)
    s3 = fit(dk(p), BOLD, tw, 6, 4.5)
    block = s1 + s2 + s3 + 3
    y = (h + block) / 2 - s1 * 0.8
    draw(c, cx, y, p["name"], BOLD, s1, align="centre")
    y -= s2 + 1.5
    draw(c, cx, y, line2, BOLD, s2, align="centre")
    y -= s3 + 1.5
    draw(c, cx, y, dk(p), BOLD, s3, align="centre")


def design_T(c, p, w, h):
    """Tape, one label: three centred lines, trim marks at each end."""
    for x in (TAPE_LEAD, w - TAPE_LEAD):
        tape_ticks(c, x, h)
    tape_text(c, p, 0, h)


def strip_len(parts):
    return sum(tape_len(p) for p in parts)


def design_S(c, parts, w, h):
    """Tape strip: several SMD labels end to end, a cut mark between each.

    Each label keeps TAPE_LEAD of blank tape on both sides, so a cut on the
    mark leaves the same margin as a single label."""
    x = 0
    tape_ticks(c, TAPE_LEAD, h)
    for p in parts:
        tape_text(c, p, x, h)
        x += tape_len(p)
        tape_ticks(c, x if p is not parts[-1] else x - TAPE_LEAD, h)


DESIGNS = {
    "A": ("Label (30347) for the Stanley cups", design_A, lambda p: LABEL),
    "T": ("1/2 in tape for the SMD boxes, trim at the ticks", design_T,
          lambda p: (tape_len(p), TAPE_H)),
}


# ------------------------------------------------------------------ data
def by_month(parts, month):
    """Keep parts with at least one DigiKey order dated in month (YYYY-MM)."""
    with open(OWNED_CSV, newline="") as f:
        orders = {r["DigiKey Part Number"]: r["Orders"] for r in csv.DictReader(f)}
    return [p for p in parts
            if any(o.strip().startswith(month)
                   for o in orders.get(p["dk"], "").split(";"))]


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
ROTATE = 90     # degrees, set by --rotate; see page(). 90 prints upright
                # on the LabelWriter Duo, both label and tape (tested 12-02)


def page(c, w, h, rotate=None):
    """Start a page for a w x h label (as read), turned for the printer.

    The LabelWriter driver's paper is portrait (narrow side across the
    feed), so a landscape page gets turned by the print dialog and comes
    out sideways. With rotate 90 or 270 the PDF page is portrait and the
    label is drawn turned a quarter turn on it, top of the text facing the
    page's left (90) or right (270) edge."""
    r = ROTATE if rotate is None else rotate
    if r == 90:
        c.setPageSize((h, w))
        c.translate(h, 0)
        c.rotate(90)
    elif r == 270:
        c.setPageSize((h, w))
        c.translate(0, w)
        c.rotate(-90)
    else:
        c.setPageSize((w, h))


def render(design, parts, path, rotate=None, mark=None):
    title, fn, size = DESIGNS[design]
    c = canvas.Canvas(path)
    c.setTitle(f"Parts labels: {title}")
    for p in parts:
        w, h = size(p)
        page(c, w, h, rotate)
        fn(c, p, w, h)
        if mark:
            # small page number for test prints, in a corner that's blank
            if design == "A":
                draw(c, w - MARGIN_R, h - MARGIN_T - 6, mark, REG, 6, 0.4, align="right")
            else:
                draw(c, 1.2 * mm, h / 2 - 2, mark, REG, 5, 0.4, align="centre")
        c.showPage()
    c.save()
    print(path, len(parts), "labels")


def render_test(design, p, path):
    """Two pages of one label, turned each way, to find which prints upright."""
    title, fn, size = DESIGNS[design]
    c = canvas.Canvas(path)
    c.setTitle(f"Rotation test: {title}")
    w, h = size(p)
    for n, r in enumerate((90, 270), 1):
        page(c, w, h, r)
        fn(c, p, w, h)
        if design == "A":
            draw(c, w - MARGIN_R, h - MARGIN_T - 6, str(n), BOLD, 7, 0.3, align="right")
        else:
            draw(c, 1.0 * mm, h / 2 - 2, str(n), BOLD, 5.5, 0.3, align="centre")
        c.showPage()
    c.save()
    print(path, "rotation test, pages 1 (90) and 2 (270)")


def chunks(parts, per):
    """Split into as few strips as per allows, sized evenly."""
    n = max(1, -(-len(parts) // per))
    k, r = divmod(len(parts), n)
    out, i = [], 0
    for j in range(n):
        m = k + (1 if j < r else 0)
        out.append(parts[i:i + m])
        i += m
    return out


def render_strips(parts, path, per):
    c = canvas.Canvas(path)
    c.setTitle("Parts labels: 1/2 in tape strips for the SMD boxes")
    strips = chunks(parts, per)
    for s in strips:
        w = strip_len(s)
        page(c, w, TAPE_H)
        design_S(c, s, w, TAPE_H)
        c.showPage()
    c.save()
    print(path, len(parts), "labels on", len(strips), "strips:",
          ", ".join(f"{len(s)} ({strip_len(s) / mm:.0f} mm)" for s in strips))
    return strips


def pages(pdf, tmp, tag, dpi=300):
    from PIL import Image
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf,
                    os.path.join(tmp, tag)], check=True)
    files = sorted((f for f in os.listdir(tmp) if f.startswith(tag + "-")),
                   key=lambda f: int(f.rsplit("-", 1)[1].split(".")[0]))
    imgs = [Image.open(os.path.join(tmp, f)).convert("RGB") for f in files]
    # review sheets show labels as read, whatever way they print
    return [i.rotate(-ROTATE, expand=True) for i in imgs] if ROTATE else imgs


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


TEST_TH = "CFR-25JB-52-4K7"      # fullest label: name, spec, bands, long dk:
TEST_SMD = "ISO1640BDR"          # typical SMD tape label


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sample", action="store_true",
                    help="only the sample parts; writes preview/ and compare.png")
    ap.add_argument("--month", metavar="YYYY-MM",
                    help="only parts with a DigiKey order dated in this month")
    ap.add_argument("--test", action="store_true",
                    help="also write test-TH.pdf and test-SMD.pdf, one label each")
    ap.add_argument("--per-strip", type=int, default=PER_STRIP,
                    help=f"SMD labels per tape strip (default {PER_STRIP})")
    ap.add_argument("--rotate", type=int, choices=(0, 90, 270), default=90,
                    help="turn each label a quarter turn on a portrait page "
                         "(see --test for which way prints upright)")
    ap.add_argument("--no-png", action="store_true", help="skip PNG previews")
    a = ap.parse_args()
    global ROTATE
    ROTATE = a.rotate
    tmp = tempfile.mkdtemp()
    try:
        sub = "preview" if a.sample else "print"
        out = os.path.join(LABELS, sub)
        os.makedirs(out, exist_ok=True)
        everything = load()
        parts = load(SAMPLE) if a.sample else everything
        if a.month:
            parts = by_month(parts, a.month)
        th = [p for p in parts if p["mount"] != "SMD"]
        smd = [p for p in parts if p["mount"] == "SMD"]
        tag = f"-{a.month}" if a.month else ""
        if a.test:
            by = {p["mpn"]: p for p in everything}
            render_test("A", by[TEST_TH], os.path.join(out, "test-TH-rotate.pdf"))
            render_test("T", by[TEST_SMD], os.path.join(out, "test-SMD-rotate.pdf"))
        if a.sample:
            fa = os.path.join(out, "design-A.pdf")
            ft = os.path.join(out, "design-T.pdf")
            render("A", th, fa)
            render("T", smd, ft)
            if a.no_png:
                return
            ia, it = pages(fa, tmp, "a"), pages(ft, tmp, "t")
            sheet(ia, len(ia), os.path.join(out, "design-A.png"))
            sheet(it, len(it), os.path.join(out, "design-T.png"))
            sheet(ia + it, len(ia), os.path.join(out, "compare.png"),
                  "A on 30347 labels (Stanley cups)  ·  T on 1/2 in tape (SMD boxes)")
            return
        fa = os.path.join(out, f"labels-TH{tag}.pdf")
        ft = os.path.join(out, f"tape-SMD{tag}.pdf")
        render("A", th, fa)
        strips = render_strips(smd, ft, a.per_strip)
        if a.no_png:
            return
        when = f" from {a.month} orders" if a.month else ""
        sheet(pages(fa, tmp, "a"), 8, os.path.join(out, f"review-labels-TH{tag}.png"),
              f"Labels, through-hole and off-board{when}: {len(th)}", scale=0.5)
        sheet(pages(ft, tmp, "t"), 1, os.path.join(out, f"review-tape-SMD{tag}.png"),
              f"Tape, SMD{when}: {len(smd)} labels on {len(strips)} strips, "
              "cut at the ticks", scale=0.6)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
