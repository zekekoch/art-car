"""Build m2_safety.pretty: library footprints with pads and holes enlarged for a milled, unplated board.
Run with KiCad's Python (see build.sh). The helpers are M1's (drive-core-m1/tools/make_fp.py), with the same
pad sizes, so the SL headers, the LEDs and the polyfuse match the boards already built."""
import sys, os, shutil
import pcbnew
from pcbnew import VECTOR2I, FromMM

PROJ = sys.argv[1]
LIB = "m2_safety"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
OUT = os.path.join(PROJ, LIB + ".pretty")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
KEEP = []          # pcbnew loses its type table if footprints are collected mid-run

def save(fp, name, descr):
    fp.SetFPID(pcbnew.LIB_ID(LIB, name))
    fp.SetLibDescription(descr)
    fp.SetValue(name)
    IO.FootprintSave(OUT, fp)
    KEEP.append(fp)

def milled(lib, src, name, drill, across, along, descr, save_it=True):
    """Copy a library footprint. `along` is the pad size along the pin row, `across` is across it."""
    fp = IO.FootprintLoad("%s/%s.pretty" % (FPDIR, lib), src)
    pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    a, b = pads[0].GetPosition(), pads[1].GetPosition()
    row_x = abs(a.x - b.x) >= abs(a.y - b.y)
    for p in pads:
        p.SetShape(pcbnew.PAD_SHAPE_RECT if p.GetNumber() == "1" else pcbnew.PAD_SHAPE_OVAL)
        p.SetSize(VECTOR2I(FromMM(along if row_x else across), FromMM(across if row_x else along)))
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
    for g in fp.GraphicalItems():                 # the board has no silkscreen; keep the outline on the fab layer
        if g.GetLayer() == pcbnew.F_SilkS:
            g.SetLayer(pcbnew.F_Fab)
    if save_it:
        save(fp, name, descr + " Pads enlarged for an unplated milled board.")
    KEEP.append(fp)
    return fp

def SL(n, save_it=True):
    return milled("Connector_Molex", "Molex_SL_171971-%04d_1x%02d_P2.54mm_Vertical" % (n, n), "SL_1x%02d_Milled" % n,
                  1.1, 2.8, 1.8, "Molex SL vertical header, %d pin, 2.54 mm." % n, save_it)
for n in (2, 3, 5):
    SL(n)

# One connector made of two shorter headers in line. An SL header body runs 2.5 mm past its end pins, so the
# halves cannot share a 2.54 mm row: the second half starts SPLIT_STEP after the first half's last pin. Same
# as M1's, so the two boards' connectors take the same pair of cable housings.
SPLIT_STEP = 5.3
def split(a, b):
    fp, fp2 = SL(a, False), SL(b, False)
    dx = FromMM((a - 1) * 2.54 + SPLIT_STEP)
    for it in list(fp2.Pads()) + list(fp2.GraphicalItems()):
        if it.Type() == pcbnew.PCB_PAD_T:
            it.SetNumber(str(int(it.GetNumber()) + a))
        elif it.Type() != pcbnew.PCB_SHAPE_T:
            continue
        fp2.Remove(it)
        it.Move(VECTOR2I(dx, 0))
        fp.Add(it)
    crt = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_CrtYd]
    xs = [v for g in crt for v in (g.GetStart().x, g.GetEnd().x)]
    ys = [v for g in crt for v in (g.GetStart().y, g.GetEnd().y)]
    for g in crt:
        fp.Remove(g)
    KEEP.extend(crt)
    r = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT)
    r.SetLayer(pcbnew.F_CrtYd)
    r.SetWidth(FromMM(0.05))
    r.SetStart(VECTOR2I(min(xs), min(ys)))
    r.SetEnd(VECTOR2I(max(xs), max(ys)))
    fp.Add(r)
    save(fp, "SL_1x%02d_Split_%d_%d_Milled" % (a + b, a, b),
         "Molex SL vertical headers, %d pin and %d pin in line, %.1f mm between the halves. Pads enlarged for an unplated milled board." % (a, b, SPLIT_STEP))
milled("LED_THT", "LED_D3.0mm", "LED_D3_Milled", 0.9, 2.4, 1.8, "3 mm LED, 2.54 mm leads. Pad 1 (square) is the cathode.")
milled("Capacitor_THT", "C_Disc_D7.5mm_W2.5mm_P5.00mm", "Polyfuse_P5_Milled", 0.9, 2.4, 2.4,
       "Radial polyfuse, 5.1 mm lead spacing (Bourns MF-R010).")
milled("Package_TO_SOT_THT", "TO-92_Inline_Wide", "TO-92_Wide_Milled", 0.9, 2.4, 1.7, "TO-92, leads spread to 2.54 mm.")
isp = milled("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical", "PinHeader_2x03_Milled", 1.0, 1.8, 1.8,
             "2x03 pin header, AVR ISP.")
# Rev A's first board came off the mill with a sliver joining pin 1 to its neighbour: every pad is 1.6 mm on the
# sides that face another pad (0.94 mm gap) and grows outward instead, away from the other column.
ISP_IN, ISP_OUT, ISP_W = 0.8, 1.6, 1.6
xs = sorted({p.GetPosition().x for p in isp.Pads()})
for p in isp.Pads():
    out = -1 if p.GetPosition().x == xs[0] else 1
    p.SetSize(VECTOR2I(FromMM(ISP_IN + ISP_OUT), FromMM(ISP_W)))
    p.SetOffset(VECTOR2I(FromMM(out * (ISP_OUT - ISP_IN) / 2), 0))
IO.FootprintSave(OUT, isp)
print("footprints written:", len(os.listdir(OUT)))
