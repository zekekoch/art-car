"""Build drive_safety.pretty: library footprints with pads and holes enlarged for a milled, unplated board.
Every part is through-hole, the same leaded parts as the breadboard. Run with KiCad's Python (see build.sh).
The helpers are the ones in drive-core-m1/tools/make_fp.py."""
import sys, os, shutil
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

PROJ = sys.argv[1]
LIB = "drive_safety"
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

def silk_to_fab(fp):
    for g in fp.GraphicalItems():                 # the board has no silkscreen; keep the outline on the fab layer
        if g.GetLayer() == pcbnew.F_SilkS:
            g.SetLayer(pcbnew.F_Fab)

def milled(lib, src, name, drill, across, along, descr):
    """Copy a library footprint. `along` is the pad size along the pin row, `across` is across it."""
    fp = IO.FootprintLoad("%s/%s.pretty" % (FPDIR, lib), src)
    pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    a, b = pads[0].GetPosition(), pads[1].GetPosition()
    row_x = abs(a.x - b.x) >= abs(a.y - b.y)
    for p in pads:
        p.SetShape(pcbnew.PAD_SHAPE_RECT if p.GetNumber() == "1" else pcbnew.PAD_SHAPE_OVAL)
        p.SetSize(VECTOR2I(FromMM(along if row_x else across), FromMM(across if row_x else along)))
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
    silk_to_fab(fp)
    save(fp, name, descr + " Pads enlarged for an unplated milled board.")
    return fp

for n in (2, 3, 5):
    milled("Connector_Molex", "Molex_SL_171971-%04d_1x%02d_P2.54mm_Vertical" % (n, n), "SL_1x%02d_Milled" % n,
           1.1, 2.8, 1.8, "Molex SL vertical header, %d pin, 2.54 mm." % n)
milled("Package_DIP", "DIP-14_W7.62mm", "DIP-14_Milled", 0.9, 2.6, 1.8, "DIP-14, 7.62 mm rows; fits the chip or a socket.")
milled("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R_Axial_P10.16_Milled", 0.9, 2.4, 2.4,
       "1/4 W axial resistor lying flat, 10.16 mm lead spacing.")
milled("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C_Disc_P5_Milled", 0.9, 2.4, 2.4, "Ceramic capacitor, 5 mm lead spacing.")
milled("LED_THT", "LED_D5.0mm", "LED_D5_Milled", 0.9, 2.4, 1.8, "5 mm LED, 2.54 mm leads. Pad 1 (square) is the cathode.")
milled("Package_TO_SOT_THT", "TO-92_Inline_Wide", "TO-92_Wide_Milled", 0.9, 2.4, 1.7, "TO-92, leads spread to 2.54 mm.")
milled("Capacitor_THT", "C_Disc_D7.5mm_W2.5mm_P5.00mm", "Polyfuse_P5_Milled", 0.9, 2.4, 2.4,
       "Radial polyfuse, 5.1 mm lead spacing (Bourns MF-R010).")
isp = milled("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical", "PinHeader_2x03_Milled", 1.0, 1.8, 1.8,
             "2x03 pin header, AVR ISP.")
# A 1.8 mm square pad 0.74 mm from a round one is a gap a 1/32" (0.79 mm) end mill only just reaches into from
# each side; the first board came off the mill with a copper sliver joining pin 1 to its neighbour. Here every
# pad is 1.6 mm on the sides that face another pad (0.94 mm gap, the 1/32" tool passes straight through) and
# grows outward instead, away from the other column, so the pad keeps its area.
ISP_IN, ISP_OUT, ISP_W = 0.8, 1.6, 1.6            # copper from the hole centre toward / away from the other column; width
xs = sorted({p.GetPosition().x for p in isp.Pads()})
for p in isp.Pads():
    out = -1 if p.GetPosition().x == xs[0] else 1
    p.SetSize(VECTOR2I(FromMM(ISP_IN + ISP_OUT), FromMM(ISP_W)))
    p.SetOffset(VECTOR2I(FromMM(out * (ISP_OUT - ISP_IN) / 2), 0))
IO.FootprintSave(OUT, isp)
print("footprints written:", len(os.listdir(OUT)))
