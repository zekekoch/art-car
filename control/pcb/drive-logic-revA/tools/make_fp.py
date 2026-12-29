"""Build drive_logic.pretty: the footprints the Logic board uses, for a milled, unplated board. Plain Python, no KiCad needed.

Footprints proven on built boards are copied from those boards' libraries, byte for byte. One is written here: the
2 x 8 box header of the link to the Outputs board.

usage: make_fp.py <project dir>
"""
import sys, os, shutil, uuid

PROJ = sys.argv[1]
LIB = "drive_logic"
OUT = os.path.join(PROJ, LIB + ".pretty")
PCB = os.path.abspath(os.path.join(PROJ, ".."))
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

M1, M2, M5 = "drive-core-m1/drive_core.pretty", "drive-safety-m2-smd/m2_safety.pretty", "drive-brake-m5-revB/m5_brake.pretty"
COPIES = [(M1, "SL_1x02_Milled"), (M1, "SL_1x03_Milled"), (M1, "SL_1x04_Milled"), (M1, "SL_1x07_Milled"),
          (M1, "Teensy41_Sockets_Milled"), (M1, "PinHeader_1x02_Milled"),
          ("drive-safety-m2-revA/drive_safety.pretty", "DIP-14_Milled"), (M2, "LED_D3_Milled"), (M5, "TP_Pin_Milled")]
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
    for i, (num, shape, x, y, w, h, drill, off) in enumerate(pads):
        o.append('\t(pad "%s" thru_hole %s\n\t\t(at %g %g)\n\t\t(size %g %g)\n\t\t(drill %g\n\t\t\t(offset %g 0)\n\t\t)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(uuid "%s")\n\t)'
                 % (num, shape, x, y, w, h, drill, off, uid("%s-p%d" % (name, i))))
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

# ---- 2 x 8 shrouded box header, 2.54 mm (3M N2516-6002RB). Pin 1 top left, odd pins on the left ------------------
# Body and courtyard are KiCad's IDC-Header_2x08_P2.54mm_Vertical. The pads are longer than the library's 1.7 mm
# across the rows, growing outward, and 1.6 mm along them, like the programming header's (M2 rev A came off the mill
# with a sliver between that header's pads).
PIN_IN, PIN_OUT, PIN_W = 0.8, (1.5, 1.1), 1.6        # OUT: odd column, even column (tracks pass between it and the board edge)
def idc(n):
    pads = []
    for k in range(2 * n):
        x, y, out = (k % 2) * 2.54, (k // 2) * 2.54, 1 if k % 2 else -1
        o = PIN_OUT[k % 2]
        pads.append((str(k + 1), "rect" if k == 0 else "oval", x, y, PIN_IN + o, PIN_W, 1.0, out * (o - PIN_IN) / 2))
    yb = (n - 1) * 2.54
    lines = (box("F.Fab", -3.18, -5.1, 5.72, yb + 5.1) + box("F.Fab", -1.98, -3.91, 4.52, yb + 3.91)
             + [("F.Fab", -3.18, yb / 2 - 2.05, -1.98, yb / 2 - 2.05, 0.1), ("F.Fab", -3.18, yb / 2 + 2.05, -1.98, yb / 2 + 2.05, 0.1)]
             + box("F.CrtYd", -3.68, -5.6, 6.22, yb + 5.6, 0.05))
    write("IDC_2x%02d_Milled" % n, "2x%02d shrouded box header, 2.54 mm, key slot on the odd side. Pads enlarged for an unplated milled board." % n, pads, lines)
idc(8)
# ---- 2 x 3 programming header, pads grown outward so that one 0.4 mm track runs between its two rows ------------
# On that inner side the copper ring round the hole is only 0.15 mm; the solder joint is on the long outer side.
PIN_IN = 0.65
pads = [(str(k + 1), "rect" if k == 0 else "oval", (k % 2) * 2.54, (k // 2) * 2.54, PIN_IN + 1.5, PIN_W, 1.0, (1 if k % 2 else -1) * (1.5 - PIN_IN) / 2) for k in range(6)]
write("PinHeader_2x03_Channel", "2x03 pin header, 2.54 mm. Pads enlarged outward for an unplated milled board; a track fits between the rows.",
      pads, box("F.Fab", -1.27, -1.27, 3.81, 6.35) + box("F.CrtYd", -1.77, -1.77, 4.31, 6.85, 0.05))
# ---- 1 x 17 pin header beside the Teensy's lower row, round 1.8 mm pads (0.4 mm of copper round the hole) -----------
pads = [(str(k + 1), "circle", k * 2.54, 0, 1.8, 1.8, 1.0, 0) for k in range(17)]
write("PinHeader_1x17_Milled", "1x17 pin header, 2.54 mm. Pads enlarged for an unplated milled board.",
      pads, box("F.Fab", -1.27, -1.27, 16 * 2.54 + 1.27, 1.27) + box("F.CrtYd", -1.35, -1.35, 16 * 2.54 + 1.35, 1.35, 0.05))
print("footprints written:", len(os.listdir(OUT)))
