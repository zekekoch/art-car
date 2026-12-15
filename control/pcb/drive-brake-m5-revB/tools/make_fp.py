"""Build m5_brake.pretty: the footprints M5 uses, for a milled, unplated board. Plain Python, no KiCad needed.

Footprints already proven on built boards are copied from those boards' libraries, byte for byte:
the SL headers, the WAGO 2601 lever block and the 10 mm electrolytic from Core (drive-core-m1), the 3 mm LED
from Steering (drive-steering-m4). Two are written here: a DO-35 diode with enlarged pads and wide-formed leads, and the Pololu
G2 high-power driver, whose hole positions and pin names are in tools/pololu_g2.py.

usage: make_fp.py <project dir>
"""
import sys, os, shutil, uuid

PROJ = sys.argv[1]
LIB = "m5_brake"
OUT = os.path.join(PROJ, LIB + ".pretty")
PCB = os.path.abspath(os.path.join(PROJ, ".."))
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

COPIES = [("drive-core-m1/drive_core.pretty", "SL_1x03_Milled"),
          ("drive-core-m1/drive_core.pretty", "SL_1x07_Split_4_3_Milled"),
          ("drive-core-m1/drive_core.pretty", "WAGO_2601_1x02_Horizontal_Milled"),
          ("drive-core-m1/drive_core.pretty", "CP_D10_P5_Milled"),
          ("drive-steering-m4/m4_steering.pretty", "LED_D3_Milled")]
for lib, name in COPIES:
    shutil.copyfile(os.path.join(PCB, lib, name + ".kicad_mod"), os.path.join(OUT, name + ".kicad_mod"))

_ns = uuid.UUID("5b1e7c90-2f4a-4c6d-9e31-8a7d0c2b4f66")
def uid(tag):
    return str(uuid.uuid5(_ns, tag))

def write(name, descr, pads, lines, texts=(), holes=(), islands=()):
    """pads: (number, shape, x, y, w, h, drill). lines: (layer, x1, y1, x2, y2, width). texts: (text, x, y, size, angle).
    holes: (x, y, drill) non-plated, no copper. islands: (number, x, y, w, h) copper rectangles on the copper side."""
    o = ['(footprint "%s"' % name, '\t(version 20260206)', '\t(generator "make_fp")', '\t(generator_version "10.0")',
         '\t(layer "F.Cu")', '\t(descr "%s")' % descr]
    for prop, val, layer, y in (("Reference", "REF**", "F.Fab", -3.0), ("Value", name, "F.Fab", 3.0)):
        o.append('\t(property "%s" "%s"\n\t\t(at 0 %g 0)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)'
                 % (prop, val, y, layer, uid(name + prop)))
    o.append('\t(attr through_hole)')
    for i, (layer, x1, y1, x2, y2, w) in enumerate(lines):
        o.append('\t(fp_line\n\t\t(start %g %g)\n\t\t(end %g %g)\n\t\t(stroke\n\t\t\t(width %g)\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t)'
                 % (x1, y1, x2, y2, w, layer, uid("%s-l%d" % (name, i))))
    for i, (s, x, y, size, ang) in enumerate(texts):
        o.append('\t(fp_text user "%s"\n\t\t(at %g %g %g)\n\t\t(layer "F.Fab")\n\t\t(uuid "%s")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %g %g)\n\t\t\t\t(thickness %g)\n\t\t\t)\n\t\t)\n\t)'
                 % (s, x, y, ang, uid("%s-t%d" % (name, i)), size, size, size * 0.15))
    for i, (num, shape, x, y, w, h, drill) in enumerate(pads):
        o.append('\t(pad "%s" thru_hole %s\n\t\t(at %g %g)\n\t\t(size %g %g)\n\t\t(drill %g)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(uuid "%s")\n\t)'
                 % (num, shape, x, y, w, h, drill, uid("%s-p%d" % (name, i))))
    for i, (x, y, drill) in enumerate(holes):
        o.append('\t(pad "" np_thru_hole circle\n\t\t(at %g %g)\n\t\t(size %g %g)\n\t\t(drill %g)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(uuid "%s")\n\t)'
                 % (x, y, drill, drill, drill, uid("%s-h%d" % (name, i))))
    for i, (num, x, y, w, h) in enumerate(islands):
        o.append('\t(pad "%s" smd rect\n\t\t(at %g %g)\n\t\t(size %g %g)\n\t\t(layers "B.Cu")\n\t\t(uuid "%s")\n\t)'
                 % (num, x, y, w, h, uid("%s-i%d" % (name, i))))
    o.append('\t(embedded_fonts no)\n)')
    open(os.path.join(OUT, name + ".kicad_mod"), "w").write("\n".join(o) + "\n")

def box(layer, x0, y0, x1, y1, w=0.1):
    return [(layer, x0, y0, x1, y0, w), (layer, x1, y0, x1, y1, w), (layer, x1, y1, x0, y1, w), (layer, x0, y1, x0, y0, w)]

# ---- DO-35 diode (1N4148). Pad 1 (square) is the cathode. --------------------------------------------
# The leads are formed wider than the usual 7.62 mm so the diode also carries its net over the tracks
# between its pads, in place of a wire link.
for pitch in (10.16, 20.32):
    m = pitch / 2
    write("DO-35_P%g_Milled" % pitch, "DO-35 axial diode, leads %g mm apart. Pad 1 (square) is the cathode. Pads enlarged for an unplated milled board." % pitch,
          [("1", "rect", 0, 0, 2.2, 2.2, 0.9), ("2", "oval", pitch, 0, 2.2, 2.2, 0.9)],
          box("F.Fab", m - 2.0, -1.0, m + 2.0, 1.0) + [("F.Fab", m - 1.4, -1.0, m - 1.4, 1.0, 0.1), ("F.Fab", 0, 0, m - 2.0, 0, 0.1), ("F.Fab", m + 2.0, 0, pitch, 0, 0.1)]
          + box("F.CrtYd", -1.35, -1.35, pitch + 1.35, 1.35, 0.05))

# ---- test pin: one 0.64 mm square header pin, fitted from the plain side ------------------------------------
# The courtyard is 2.6 mm square, the outside of a 1x1 jumper-wire ("Dupont") housing, which caps the pin when
# it is not in use (Zeke, 15 December 2026).
write("TP_Pin_Milled", "Test pin: one pin of a 0.1 in breakaway header, capped with a 1x1 jumper-wire housing. Pad enlarged for an unplated milled board.",
      [("1", "circle", 0, 0, 2.0, 2.0, 1.0)], box("F.Fab", -1.27, -1.27, 1.27, 1.27) + box("F.CrtYd", -1.3, -1.3, 1.3, 1.3, 0.05))

# ---- Pololu G2 high-power motor driver 24v13 / 18v17 -----------------------------------------------------
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pololu_g2.py")).read())
pads, texts, islands = [], [], []
seen = {}
for i, (name, x, y, w, h) in enumerate(POLOLU_PINS):
    tx, ty = POLOLU_XY(x, y)
    pads.append((name, "rect" if i == 0 else "oval", tx, ty, w, h, POLOLU_DRILL))
    if name in seen:                  # two header pins of one name: one copper island under both, as on the WAGO blocks
        ox, oy, ow, oh = seen[name]
        x0, x1 = min(ox - ow / 2, tx - w / 2), max(ox + ow / 2, tx + w / 2)
        y0, y1 = min(oy - oh / 2, ty - h / 2), max(oy + oh / 2, ty + h / 2)
        if tx == ox:                  # a column: the island is as wide as the narrower pad
            x0, x1 = tx - min(w, ow) / 2, tx + min(w, ow) / 2
        islands.append((name, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0))
    else:
        inside = 2.6 if y < POLOLU_L / 2 else -2.6          # the name goes on the driver's side of its hole
        texts.append((POLOLU_LABEL.get(name, name), tx + (0.6 if name in ("VIN", "OUTA", "OUTB", "GND") else 0), ty + inside, 0.6, 90))
    seen[name] = (tx, ty, w, h)
x0, y0 = POLOLU_XY(0, 0)
write("Pololu_G2_md31_Milled", "Pololu G2 high-power motor driver 24v13 or 18v17 (board md31a), 20.3 x 33.0 mm, component side up on header pins. "
      "Pad names are the names printed on the driver. Pads enlarged for an unplated milled board.",
      pads, box("F.Fab", x0, y0, x0 + POLOLU_W, y0 + POLOLU_L) + box("F.CrtYd", x0 - 0.25, y0 - 0.25, x0 + POLOLU_W + 0.25, y0 + POLOLU_L + 0.25, 0.05),
      texts, islands=islands)
print("footprints written:", len(os.listdir(OUT)))
