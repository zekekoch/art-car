"""Add to m3_oneboard.pretty the through-hole footprints with pads and holes enlarged for a milled,
unplated board. Run with KiCad's Python (see build.sh). The helper is the one in
drive-core-m1/tools/make_fp.py. The AQW footprint (a copy) and anything else in the folder are left alone."""
import sys, os
import pcbnew
from pcbnew import VECTOR2I, FromMM

PROJ = sys.argv[1]
LIB = "m3_oneboard"
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
OUT = os.path.join(PROJ, LIB + ".pretty")
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
KEEP = []          # pcbnew loses its type table if footprints are collected mid-run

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
    for g in fp.GraphicalItems():                 # the board has no silkscreen; keep the outline on the fab layer
        if g.GetLayer() == pcbnew.F_SilkS:
            g.SetLayer(pcbnew.F_Fab)
    fp.SetFPID(pcbnew.LIB_ID(LIB, name))
    fp.SetLibDescription(descr + " Pads enlarged for an unplated milled board.")
    fp.SetValue(name)
    path = os.path.join(OUT, name + ".kicad_mod")
    if os.path.exists(path):
        os.remove(path)
    IO.FootprintSave(OUT, fp)
    KEEP.append(fp)

for n in (2, 5, 8):
    milled("Connector_Molex", "Molex_SL_171971-%04d_1x%02d_P2.54mm_Vertical" % (n, n), "SL_1x%02d_Milled" % n,
           1.1, 2.8, 1.8, "Molex SL vertical header, %d pin, 2.54 mm." % n)
milled("Package_DIP", "DIP-16_W7.62mm", "DIP-16_Milled", 0.9, 2.6, 1.8, "DIP-16, 7.62 mm rows; fits the chip or a socket.")
milled("Package_TO_SOT_THT", "TO-92_Inline_Wide", "TO-92_Wide_Milled", 0.9, 2.4, 1.7, "TO-92, leads spread to 2.54 mm.")
milled("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "PinHeader_1x02_Milled", 1.0, 2.4, 1.8, "1x02 pin header.")
milled("Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical", "PinSocket_1x06_Milled", 1.0, 2.4, 1.8,
       "1x06 row, 2.54 mm: a socket strip, or the breakout's own header pins soldered straight in.")
milled("LED_THT", "LED_D3.0mm", "LED_D3_Milled", 0.9, 2.4, 1.8, "3 mm LED, 2.54 mm leads. Pad 1 (square) is the cathode.")
milled("Capacitor_THT", "CP_Radial_D5.0mm_P2.00mm", "CP_D5_P2_Milled", 0.8, 2.4, 1.5,
       "Radial electrolytic, 5 mm can, 2.0 mm lead spacing (Panasonic ECE-A1HKA100). Pad 1 (square) is +.")
milled("Converter_DCDC", "Converter_DCDC_TRACO_TME_03xxS_05xxS_12xxS_Single_THT", "SIP-4_DCDC_Milled", 0.9, 2.8, 1.8,
       "1 W isolated DC-DC, SIP-4, 2.54 mm (Murata NME0509SC; Mornsun B0509S and Traco TME share the pinout).")
# The PhotoMOS footprint is a copy from ../sevcon-photomos-interface. Two changes for this board, made once:
# U5 and U6 sit end to end on the 2.54 mm ladder, 0.4 mm between bodies, like two DIPs in a row of sockets, so
# the courtyard is trimmed to the 9.78 mm body plus 0.15 mm; and the outline moves off the silkscreen layer.
aqw = IO.FootprintLoad(OUT, "Panasonic_AQW21xEHA_SMD")
lim = FromMM(5.04)
for g in aqw.GraphicalItems():
    if g.GetLayer() == pcbnew.F_SilkS:
        g.SetLayer(pcbnew.F_Fab)
    if g.GetLayer() == pcbnew.F_CrtYd:
        a_, b_ = g.GetStart(), g.GetEnd()
        g.SetStart(VECTOR2I(a_.x, max(-lim, min(lim, a_.y)))); g.SetEnd(VECTOR2I(b_.x, max(-lim, min(lim, b_.y))))
os.remove(os.path.join(OUT, "Panasonic_AQW21xEHA_SMD.kicad_mod"))
IO.FootprintSave(OUT, aqw)
KEEP.append(aqw)
print("footprints written; folder now holds:", len(os.listdir(OUT)))
