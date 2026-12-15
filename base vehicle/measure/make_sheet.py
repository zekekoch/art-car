#!/usr/bin/env python3
"""Generate the base-vehicle measurement sheet (measurement-sheet.html).

    python3 make_sheet.py

No dependencies. Drawings are schematic: footprint 121 x 45 in, 55 in
wheelbase and the tower position are the estimates from the walkthrough video
of 28 Oct 2026 (see ../walkthrough/plan.svg). Print the HTML from a browser,
or use measurement-sheet.pdf.

Drawing orientation matches ../walkthrough/plan.svg: FRONT (tower) on the
left of the page, so the vehicle's LEFT side is at the bottom of the plan.
"""
from pathlib import Path

# --- video estimates, inches -------------------------------------------------
L, W = 121.0, 45.0            # perimeter frame
FA, RA = 22.0, 77.0           # axle stations measured from the front face
TIRE_D, TIRE_W = 18.0, 5.7
TIRE_Y = 16.15                # inner face of tire from centreline
TOWER = (2.0, 30.0, 17.0)     # x0, x1, half width
DECK, RAIL = 20.0, 4.0        # deck-top height and rail depth: drawing only
TOWER_H = 46.0                # drawing only

INK, SOFT = "#111", "#888"


def badge(x, y, key):
    w = 3.4 + 2.0 * len(key)
    return (f'<rect x="{x - w / 2:.2f}" y="{y - 2.6:.2f}" width="{w:.2f}" height="5.2" rx="2.6" '
            f'fill="#fff" stroke="{INK}" stroke-width=".35"/>'
            f'<text x="{x:.2f}" y="{y + 1.25:.2f}" text-anchor="middle" font-size="3.5" '
            f'font-weight="700" fill="{INK}">{key}</text>')


def dim(x1, y1, x2, y2, key, t=None):
    """Dimension line with end ticks and a key badge. t = badge position 0..1."""
    t = 0.5 if t is None else t
    horiz = abs(y2 - y1) < abs(x2 - x1)
    tk = 1.6
    ticks = ""
    for (x, y) in ((x1, y1), (x2, y2)):
        if horiz:
            ticks += f'<line x1="{x}" y1="{y - tk}" x2="{x}" y2="{y + tk}"/>'
        else:
            ticks += f'<line x1="{x - tk}" y1="{y}" x2="{x + tk}" y2="{y}"/>'
    bx, by = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
    return (f'<g stroke="{INK}" stroke-width=".35" fill="none">'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>{ticks}</g>' + badge(bx, by, key))


def ext(x1, y1, x2, y2):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{SOFT}" stroke-width=".2"/>'


def label(x, y, s, size=3.2, anchor="middle", fill=SOFT, weight="400"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}">{s}</text>')


def plan_svg():
    h = W / 2
    t0, t1, th = TOWER
    p = []
    # body, tower, bumper, tires
    p.append(f'<rect x="-5" y="{-h + 3}" width="5" height="{W - 6}" fill="none" stroke="{SOFT}" stroke-width=".35" stroke-dasharray="1.5 1"/>')
    p.append(f'<rect x="0" y="{-h}" width="{L}" height="{W}" fill="#f4f4f4" stroke="{INK}" stroke-width=".6"/>')
    for ax in (FA, RA):
        for s in (-1, 1):
            y = TIRE_Y if s > 0 else -TIRE_Y - TIRE_W
            p.append(f'<rect x="{ax - TIRE_D / 2}" y="{y}" width="{TIRE_D}" height="{TIRE_W}" rx="1.2" fill="#cfcfcf" stroke="{INK}" stroke-width=".35"/>')
        p.append(f'<line x1="{ax}" y1="{-h - 9}" x2="{ax}" y2="{h + 4}" stroke="{INK}" stroke-width=".25" stroke-dasharray="4 1 1 1"/>')
    p.append(f'<rect x="{t0}" y="{-th}" width="{t1 - t0}" height="{2 * th}" fill="#e2e2e2" stroke="{INK}" stroke-width=".45"/>')
    p.append(label((t0 + t1) / 2, -9, "tower"))
    # centreline
    p.append(f'<line x1="-9" y1="0" x2="{L + 6}" y2="0" stroke="{SOFT}" stroke-width=".2" stroke-dasharray="6 1.5 1 1.5"/>')
    # diagonals
    p.append(f'<line x1="0" y1="{h}" x2="{L}" y2="{-h}" stroke="{INK}" stroke-width=".3" stroke-dasharray="2 1.2"/>')
    p.append(f'<line x1="0" y1="{-h}" x2="{L}" y2="{h}" stroke="{INK}" stroke-width=".3" stroke-dasharray="2 1.2"/>')
    p.append(badge(L * 0.80, -h * 0.60, "C"))
    p.append(badge(L * 0.80, h * 0.60, "D"))
    # chain along the left (bottom) side
    y1, y2 = h + 9, h + 17
    for x in (0, FA, RA, L):
        p.append(ext(x, h + 1, x, y2 + 2))
    p.append(dim(0, y1, FA, y1, "G"))
    p.append(dim(FA, y1, RA, y1, "F"))
    p.append(dim(RA, y1, L, y1, "E"))
    p.append(dim(0, y2, L, y2, "A"))
    # widths
    for x, k in ((-11, "B1"), (L + 9, "B3")):
        p.append(ext(min(x, 0) if x < 0 else L, -h, x + (-2 if x < 0 else 2), -h))
        p.append(ext(min(x, 0) if x < 0 else L, h, x + (-2 if x < 0 else 2), h))
        p.append(dim(x, -h, x, h, k))
    p.append(dim(54, -h, 54, h, "B2", 0.3))
    # tire spans (outside to outside), marked at the top of each axle line
    p.append(badge(FA, -h - 9, "H"))
    p.append(badge(RA, -h - 9, "J"))
    # tire face to rail face
    p.append(badge(RA + 14, h - 2.2, "K"))
    p.append(f'<line x1="{RA + 9}" y1="{h - 2.2}" x2="{RA + 11.2}" y2="{h - 2.2}" stroke="{INK}" stroke-width=".3"/>')
    # tower
    yt = -h - 17
    p.append(ext(0, -h - 1, 0, yt - 2))
    p.append(ext(t0, -th, t0, yt - 2))
    p.append(ext(t1, -th, t1, yt - 2))
    p.append(dim(0, yt, t0, yt, "T1", -1.6))
    p.append(dim(t0, yt, t1, yt, "T2"))
    p.append(dim(36, -th, 36, th, "T3", 0.72))
    p.append(ext(t1, -th, 38, -th))
    p.append(ext(t1, th, 38, th))
    p.append(dim(t0 + 9, th, t0 + 9, h, "T4"))
    # bumper overhang
    p.append(badge(-5, -h + 0.5, "U"))
    p.append(badge(L + 5, h - 8, "V"))
    # words
    p.append(label(-13, -h - 8, "FRONT", 4, "start", INK, "700"))
    p.append(label(L + 14, -h - 8, "REAR", 4, "end", INK, "700"))
    p.append(label(L / 2 + 22, -h - 3, "RIGHT side"))
    p.append(label(L / 2 + 22, h + 5, "LEFT side"))
    p.append(label(L + 1.5, -h - 2.5, "station 0", 3, "start", INK, "700"))
    p.append(f'<line x1="{L}" y1="{-h - 6}" x2="{L}" y2="{h + 1}" stroke="{INK}" stroke-width="1.1"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-20 -48 162 92" '
            f'font-family="Helvetica, Arial, sans-serif">{"".join(p)}</svg>')


def elevations_svg():
    p = []
    r = TIRE_D / 2
    t0, t1, th = TOWER
    top = -DECK
    # ---- side view (left side of vehicle, front on the left) ----
    p.append(f'<line x1="-14" y1="0" x2="{L + 14}" y2="0" stroke="{INK}" stroke-width=".5"/>')
    for ax in (FA, RA):
        p.append(f'<circle cx="{ax}" cy="{-r}" r="{r}" fill="#cfcfcf" stroke="{INK}" stroke-width=".4"/>')
        p.append(f'<circle cx="{ax}" cy="{-r}" r="{r * 0.45}" fill="#fff" stroke="{INK}" stroke-width=".3"/>')
    p.append(f'<rect x="0" y="{top}" width="{L}" height="{RAIL}" fill="#f4f4f4" stroke="{INK}" stroke-width=".55"/>')
    p.append(f'<rect x="{t0}" y="{top - TOWER_H}" width="{t1 - t0}" height="{TOWER_H}" fill="#e2e2e2" stroke="{INK}" stroke-width=".45"/>')
    p.append(f'<rect x="52" y="{top - 7}" width="34" height="7" fill="none" stroke="{SOFT}" stroke-width=".35" stroke-dasharray="1.5 1"/>')
    p.append(label(69, top - 9, "tallest thing on the deck"))
    p.append(f'<rect x="40" y="{top + RAIL}" width="24" height="6" fill="none" stroke="{SOFT}" stroke-width=".35" stroke-dasharray="1.5 1"/>')
    # deck heights at the two ends
    p.append(dim(-9, 0, -9, top, "L1"))
    p.append(ext(-11, top, 0, top))
    p.append(dim(L + 9, 0, L + 9, top, "L2"))
    p.append(ext(L, top, L + 11, top))
    # rail depth, clearance
    p.append(dim(100, top, 100, top + RAIL, "M", -1.3))
    p.append(dim(52, 0, 52, top + RAIL + 6, "N", 0.42))
    # tire diameters
    p.append(dim(FA + r + 4, 0, FA + r + 4, -TIRE_D, "P1", 0.45))
    p.append(ext(FA, -TIRE_D, FA + r + 6, -TIRE_D))
    p.append(dim(RA + r + 4, 0, RA + r + 4, -TIRE_D, "P2", 0.45))
    p.append(ext(RA, -TIRE_D, RA + r + 6, -TIRE_D))
    # tower and other heights above deck
    p.append(dim(36, top, 36, top - TOWER_H, "Q"))
    p.append(ext(t1, top - TOWER_H, 38, top - TOWER_H))
    p.append(dim(90, top, 90, top - 7, "R", 1.7))
    p.append(label(-14, top - TOWER_H - 5, "LEFT SIDE VIEW", 4, "start", INK, "700"))
    p.append(label(-14, 6, "FRONT", 3.4, "start"))
    p.append(label(L + 14, 6, "REAR", 3.4, "end"))
    # ---- front view ----
    ox = 182.0
    h = W / 2
    p.append(f'<line x1="{ox - 32}" y1="0" x2="{ox + 32}" y2="0" stroke="{INK}" stroke-width=".5"/>')
    for s in (-1, 1):
        x = ox + (TIRE_Y if s > 0 else -TIRE_Y - TIRE_W)
        p.append(f'<rect x="{x}" y="{-TIRE_D}" width="{TIRE_W}" height="{TIRE_D}" rx="1.4" fill="#cfcfcf" stroke="{INK}" stroke-width=".4"/>')
    p.append(f'<rect x="{ox - h}" y="{top}" width="{W}" height="{RAIL}" fill="#f4f4f4" stroke="{INK}" stroke-width=".55"/>')
    p.append(f'<rect x="{ox - th}" y="{top - TOWER_H}" width="{2 * th}" height="{TOWER_H}" fill="#e2e2e2" stroke="{INK}" stroke-width=".45"/>')
    y = 7
    p.append(ext(ox - TIRE_Y - TIRE_W, 0, ox - TIRE_Y - TIRE_W, y + 2))
    p.append(ext(ox + TIRE_Y + TIRE_W, 0, ox + TIRE_Y + TIRE_W, y + 2))
    p.append(dim(ox - TIRE_Y - TIRE_W, y, ox + TIRE_Y + TIRE_W, y, "H"))
    p.append(dim(ox + TIRE_Y, -TIRE_D - 3.5, ox + TIRE_Y + TIRE_W, -TIRE_D - 3.5, "W", 2.2))
    p.append(dim(ox - th, top - TOWER_H - 5, ox + th, top - TOWER_H - 5, "T3"))
    p.append(dim(ox - h, top - 9, ox + h, top - 9, "B1", 0.3))
    p.append(ext(ox - h, top, ox - h, top - 11))
    p.append(ext(ox + h, top, ox + h, top - 11))
    p.append(label(ox - 32, top - TOWER_H - 12, "FRONT VIEW", 4, "start", INK, "700"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-20 -84 238 94" '
            f'font-family="Helvetica, Arial, sans-serif">{"".join(p)}</svg>')


def table(rows, head=("Key", "Measure", "Video est.", "Measured (in)")):
    out = ['<table class="m"><thead><tr>' + "".join(f"<th>{c}</th>" for c in head) + "</tr></thead><tbody>"]
    for key, what, est in rows:
        out.append(f'<tr><td class="k">{key}</td><td>{what}</td><td class="e">{est}</td><td class="b"></td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def blank_table(head, n, widths):
    cols = "".join(f'<col style="width:{w}">' for w in widths)
    out = [f'<table class="m blank"><colgroup>{cols}</colgroup><thead><tr>' +
           "".join(f"<th>{c}</th>" for c in head) + "</tr></thead><tbody>"]
    for i in range(n):
        out.append("<tr>" + "".join(f'<td class="b">{i + 1 if j == 0 else ""}</td>' for j in range(len(head))) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


PLAN_ROWS = [
    ("A", "Frame length, rear face to front face of the perimeter frame (not the bumper)", "121"),
    ("B1", "Frame width outside the rails, at the front", "45"),
    ("B2", "Frame width outside the rails, at the middle", "45"),
    ("B3", "Frame width outside the rails, at the rear", "45"),
    ("C", "Diagonal: left-front corner to right-rear corner", "129"),
    ("D", "Diagonal: right-front corner to left-rear corner (square frame: C = D)", "129"),
    ("E", "Rear face to rear axle centre. Left side ______  Right side ______", "44"),
    ("F", "Wheelbase, axle centre to axle centre. Left ______  Right ______", "55"),
    ("G", "Front axle centre to front face. Left ______  Right ______  (E + F + G = A)", "22"),
    ("H", "Front tires, outside face to outside face", ""),
    ("J", "Rear tires, outside face to outside face", ""),
    ("K", "Tire outer face past rail outer face (+ out, − tucked in). LF ____ RF ____ LR ____ RR ____", ""),
    ("T1", "Frame front face to the tower's front face", "2"),
    ("T2", "Tower length, front face to rear face", "28"),
    ("T3", "Tower width", "34"),
    ("T4", "Left rail outer face to the tower's left face", "5.5"),
    ("U", "Front bumper: how far past the frame front face, and its width", ""),
    ("V", "Anything past the rear face (hitch receiver, plate): how far out, and its offset", ""),
]

ELEV_ROWS = [
    ("L1", "Ground to deck top at the front. Left corner ______  Right corner ______", ""),
    ("L2", "Ground to deck top at the rear. Left corner ______  Right corner ______", ""),
    ("M", "Perimeter rail tube: height ______ × width ______  wall thickness if an end is open ______", ""),
    ("N", "Ground to the lowest thing under the frame: clearance ______  what it is ______  station ______", ""),
    ("P1", "Front tire diameter ______  and the size printed on the sidewall ______", "18"),
    ("P2", "Rear tire diameter ______  and the size printed on the sidewall ______", "18"),
    ("W", "Tire width. Front ______  Rear ______", "5.7"),
    ("Q", "Tower height above the deck top ______  top bar length ______", ""),
    ("R", "Tallest thing on the deck other than the tower: height above deck ______  what ______  station ______", ""),
]

CSS = """
@page { size: letter portrait; margin: 0.5in; }
* { box-sizing: border-box; }
body { font: 10.5pt/1.35 Helvetica, Arial, sans-serif; color: #111; margin: 0 auto; max-width: 7.5in; }
h1 { font-size: 17pt; margin: 0 0 2pt; }
h2 { font-size: 12pt; margin: 10pt 0 3pt; border-bottom: 1.5pt solid #111; padding-bottom: 2pt; }
p, li { margin: 3pt 0; }
ol, ul { margin: 3pt 0; padding-left: 16pt; }
.sub { color: #555; font-size: 9.5pt; }
.fill { display: flex; gap: 18pt; margin: 6pt 0 2pt; font-size: 10pt; }
.fill span { flex: 1; border-bottom: .75pt solid #111; padding-bottom: 1pt; }
.page { break-after: page; }
.page:last-child { break-after: auto; }
svg { display: block; width: 100%; height: auto; }
figure { margin: 4pt auto; width: 84%; }
table.m { width: 100%; border-collapse: collapse; font-size: 9pt; }
table.m th { text-align: left; font-size: 8.5pt; text-transform: uppercase; letter-spacing: .04em;
  border-bottom: 1pt solid #111; padding: 2pt 4pt; }
table.m td { border-bottom: .5pt solid #999; padding: 3pt 4pt; vertical-align: bottom; }
table.m td.k { font-weight: 700; width: 30pt; }
table.m td.e { color: #777; width: 54pt; }
table.m td.b { width: 86pt; border-left: .5pt solid #999; }
table.blank td.b { width: auto; height: 19pt; color: #999; font-size: 8pt; vertical-align: middle; }
table.blank td.b + td.b { border-left: .5pt solid #999; }
.cols { display: flex; gap: 18pt; }
.cols > div { flex: 1; }
.box { list-style: none; padding-left: 0; }
.box li::before { content: "☐  "; }
@media screen { body { padding: 24px; } .page { margin-bottom: 40px; } }
"""

HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Base vehicle measurement sheet</title>
<style>{CSS}</style></head><body>

<section class="page">
<h1>Base vehicle measurement sheet</h1>
<p class="sub">For the 1:12 printed model. Drawings are schematic, built from the 28 Oct walkthrough video; the grey
"video est." numbers are there so a reading that is far off stands out. Write inches and fractions (38 5/8).</p>
<div class="fill"><span>Date:</span><span>Measured by:</span><span>Tire pressure checked: Y / N</span></div>

<h2>Three datums: every number is taken from one of these</h2>
<ol>
<li><b>Station</b> = distance forward from the <b>rear face</b> of the perimeter frame (station 0, heavy line on the plan).
Hook the tape on the rear face and leave it lying along the left rail.</li>
<li><b>Offset</b> = distance in from the <b>outer face of the left rail</b> (left = your left when sitting facing forward).</li>
<li><b>Height</b> = above (+) or below (−) the <b>top surface of the perimeter rail</b> ("deck top").</li>
</ol>
<p>Park on the flattest concrete available. Accuracy that matters: ±1/8 in for the frame, rails, cross members and
wheels; ±1/2 in for everything else.</p>

<h2>Plan view: frame, wheels, tower</h2>
<figure>{plan_svg()}</figure>
{table(PLAN_ROWS[:9])}
</section>

<section class="page">
<h2>Tire spans, tower and overhangs (keys are on the plan view)</h2>
{table(PLAN_ROWS[9:])}

<h2>Side and front views: heights, tires, tower</h2>
<figure>{elevations_svg()}</figure>
{table(ELEV_ROWS)}
</section>

<section class="page">
<h2>Bays and keep-out volumes</h2>
<p class="sub">One row per block that sits on or hangs below the frame: battery bay, electronics bay, motor bay, rear bays,
side skirts, the clear cover. Each prints as a plain box, so outer extents are all that is needed.</p>
{blank_table(("#", "What", "Station: from – to", "Offset: from – to", "Height: top / bottom"), 10,
             ("5%", "27%", "23%", "23%", "22%"))}

<h2>Cross members and rails inside the perimeter</h2>
<p class="sub">Every tube that spans the frame or runs lengthwise inside it, front to rear. These are what the pod-mount
carrier can bolt to. Station is to the member's rear face. For lengthwise tubes give the offset and write "long" under
station.</p>
{blank_table(("#", "Station (rear face)", "Tube: height × width", "Top flush with deck? If not, how far below", "Offset: from – to", "Notes"), 14,
             ("5%", "16%", "17%", "24%", "16%", "22%"))}

</section>

<section class="page">
<h2>Existing attachment points on the perimeter</h2>
<p class="sub">Receiver tubes, welded tabs, brackets and bolt holes on the outside or top of the perimeter rails.</p>
{blank_table(("#", "What and size", "Side (L / R / front / rear)", "Station", "Height", "Notes"), 10,
             ("5%", "27%", "20%", "14%", "12%", "22%"))}

<div class="cols">
<div>
<h2>Photos for dimensions</h2>
<ul class="box">
<li>Stand well back and use 3× zoom; camera at the height of the thing photographed</li>
<li>Yardstick or tape laid in the plane being shot</li>
<li>Left side, square on</li>
<li>Right side, square on</li>
<li>Front, square on</li>
<li>Rear, square on</li>
<li>Top, from a ladder: front half, rear half</li>
<li>Close-up of each cross-member joint, tape in frame</li>
<li>Each wheel from the side and from above</li>
<li>Underside, front and rear, as far as the phone reaches</li>
</ul>
</div>
<div>
<h2>Scan or walk-around</h2>
<ul class="box">
<li>Shade or overcast: matte black in sun scans badly</li>
<li>LiDAR scan (Polycam or Scaniverse), export OBJ or USDZ</li>
<li>Or 60–100 overlapping photos: two laps, one at waist height, one overhead</li>
<li>Four strips of blue tape on the deck at measured spacing, for scale checks</li>
<li>Files go in <code>base vehicle/measure/</code></li>
</ul>
<h2>Notes</h2>
<p style="height:1.5in"></p>
</div>
</div>
</section>

</body></html>
"""

if __name__ == "__main__":
    out = Path(__file__).with_name("measurement-sheet.html")
    out.write_text(HTML, encoding="utf-8")
    print("wrote", out)
