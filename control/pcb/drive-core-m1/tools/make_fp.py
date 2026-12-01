"""Build drive_core.pretty: library footprints with pads and holes enlarged for a milled, unplated board,
plus the Teensy 4.1 socket footprint. Run with KiCad's Python (see build.sh)."""
import sys, os, shutil
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

PROJ = sys.argv[1]
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
OUT = os.path.join(PROJ, "drive_core.pretty")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)

def save(fp, name, descr):
    fp.SetFPID(pcbnew.LIB_ID("drive_core", name))
    fp.SetLibDescription(descr)
    fp.SetValue(name)
    IO.FootprintSave(OUT, fp)

def milled(lib, src, name, drill, across, along, descr):
    """Copy a library footprint. `along` is the pad size along the pin row, `across` is across it."""
    fp = IO.FootprintLoad("%s/%s.pretty" % (FPDIR, lib), src)
    pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    a, b = pads[0].GetPosition(), pads[1].GetPosition()
    row_x = abs(a.x - b.x) >= abs(a.y - b.y)
    for p in pads:
        first = p.GetNumber() == "1"
        p.SetShape(pcbnew.PAD_SHAPE_RECT if first else pcbnew.PAD_SHAPE_OVAL)
        p.SetSize(VECTOR2I(FromMM(along if row_x else across), FromMM(across if row_x else along)))
        p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE) if hasattr(p, "SetDrillShape") else None
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
    for g in fp.GraphicalItems():                 # the board has no silkscreen; keep the outline on the fab layer
        if g.GetLayer() == pcbnew.F_SilkS:
            g.SetLayer(pcbnew.F_Fab)
    save(fp, name, descr + " Pads enlarged for an unplated milled board.")
    return fp

SL = {}
for n in (2, 3, 4, 5, 7, 8, 10):
    SL[n] = lambda n=n: milled("Connector_Molex", "Molex_SL_171971-%04d_1x%02d_P2.54mm_Vertical" % (n, n), "SL_1x%02d_Milled" % n,
                               1.1, 2.8, 1.8, "Molex SL vertical header, %d pin, 2.54 mm." % n)
    SL[n]()

# One connector made of two shorter headers side by side. An SL header body runs 2.5 mm past its end pins,
# so the halves cannot share a 2.54 mm row: the second half starts SPLIT_STEP after the first half's last pin.
SPLIT_STEP = 5.3
KEEP = []
def split(a, b):
    fp, fp2 = SL[a](), SL[b]()
    KEEP.extend([fp, fp2])      # pcbnew loses its type table if these are collected mid-run
    dx = FromMM((a - 1) * 2.54 + SPLIT_STEP)
    for it in list(fp2.Pads()) + list(fp2.GraphicalItems()):
        if it.Type() == pcbnew.PCB_PAD_T:
            it.SetNumber(str(int(it.GetNumber()) + a))
        elif it.Type() != pcbnew.PCB_SHAPE_T:
            continue
        fp2.Remove(it)
        it.Move(VECTOR2I(dx, 0))
        fp.Add(it)
    # one courtyard around both halves in place of the two overlapping ones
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
for a, b in ((4, 4), (5, 5), (4, 3)):
    split(a, b)
def wago(n):
    """WAGO 2601 horizontal lever block. Each pole has two solder pins 5 mm apart; a copper strip joins them
    into one island, so the pole is one piece of copper and both pins share the lever force. The rear pin
    (away from the wire entry) is listed first: placement and routing use it."""
    fp = pcbnew.FootprintLoad("%s/TerminalBlock_WAGO.pretty" % FPDIR, "TerminalBlock_WAGO_2601-11%02d_1x%02d_P3.50mm_Horizontal" % (n, n))
    pads = sorted(fp.Pads(), key=lambda p: (int(p.GetNumber()), p.GetPosition().y))
    for p in pads:
        fp.Remove(p)
    for p in pads:                                # rear, front, rear, front ...
        p.SetShape(pcbnew.PAD_SHAPE_RECT if p.GetNumber() == "1" else pcbnew.PAD_SHAPE_OVAL)
        p.SetSize(VECTOR2I(FromMM(2.6), FromMM(2.8)))
        p.SetDrillSize(VECTOR2I(FromMM(1.2), FromMM(1.2)))
        fp.Add(p)
    for k in range(n):
        rear, front = pads[2 * k].GetPosition(), pads[2 * k + 1].GetPosition()
        assert rear.x == front.x and abs(ToMM(front.y - rear.y) - 5.0) < 1e-6
        b = pcbnew.PAD(fp)
        b.SetNumber(str(k + 1)); b.SetAttribute(pcbnew.PAD_ATTRIB_SMD); b.SetShape(pcbnew.PAD_SHAPE_RECT)
        b.SetSize(VECTOR2I(FromMM(2.6), FromMM(5.0)))
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.B_Cu); b.SetLayerSet(ls)
        b.SetPosition(VECTOR2I(rear.x, (rear.y + front.y) // 2))
        fp.Add(b)
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            g.SetLayer(pcbnew.F_Fab)
    save(fp, "WAGO_2601_1x%02d_Horizontal_Milled" % n, "WAGO 2601-11%02d lever terminal block, %d pole, 3.5 mm pitch, wire entry parallel "
         "to the board. Each pole is one copper island under both of its pins, for an unplated milled board." % (n, n))
for n in (2, 4):
    wago(n)
milled("Package_TO_SOT_THT", "TO-92_Inline_Wide", "TO-92_Wide_Milled", 0.9, 2.4, 1.7, "TO-92, leads spread to 2.54 mm.")
milled("Package_TO_SOT_THT", "TO-220-2_Vertical", "TO-220-2_Milled", 1.3, 3.4, 2.8, "TO-220-2 vertical.")
milled("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "DO-41_P10.16_Milled", 1.1, 2.4, 2.4, "DO-41 axial diode.")
milled("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", "CP_D10_P5_Milled", 1.0, 2.6, 2.4, "Radial electrolytic, 10 mm.")
milled("Converter_DCDC", "Converter_DCDC_TRACO_TSR-1_THT", "TSR-1_Milled", 1.0, 2.8, 1.8, "Traco TSR 1 SIP-3.")
milled("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "PinHeader_1x02_Milled", 1.0, 2.4, 1.8, "1x02 pin header.")
milled("Capacitor_THT", "C_Disc_D7.5mm_W2.5mm_P5.00mm", "Polyfuse_P5_Milled", 0.9, 2.4, 2.4,
       "Radial polyfuse, 5.1 mm lead spacing (Bourns MF-R050).")

# ---- Teensy 4.1 on two 1x24 socket strips ------------------------------------------
# Top view, USB to the left. Pads 1-24 run left to right along the lower row (GND, 0 ... 32);
# pads 48 down to 25 run left to right along the upper row (VIN, GND, 3V3, 23 ... 33).
b = pcbnew.BOARD()
fp = pcbnew.FOOTPRINT(b)
fp.SetReference("U**")
ROW = 15.24
LOW = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "3V3", "24", "25", "26", "27", "28", "29", "30", "31", "32"]
UP = ["VIN", "GND", "3V3", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13", "GND", "41", "40", "39", "38", "37", "36", "35", "34", "33"]
def pad(num, x, y):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_RECT if num == 1 else pcbnew.PAD_SHAPE_OVAL)
    p.SetSize(VECTOR2I(FromMM(1.8), FromMM(2.8)))
    p.SetDrillSize(VECTOR2I(FromMM(1.0), FromMM(1.0)))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
    fp.Add(p)
def line(layer, x1, y1, x2, y2, w=0.12):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); s.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
    s.SetLayer(layer); s.SetWidth(FromMM(w)); fp.Add(s)
def text(s, x, y, layer, size=0.8, ang=0):
    t = pcbnew.PCB_TEXT(fp); t.SetText(s); t.SetPosition(VECTOR2I(FromMM(x), FromMM(y))); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
    if ang: t.SetTextAngleDegrees(ang)
    fp.Add(t)
for i in range(24):
    pad(i + 1, i * 2.54, ROW)
    pad(48 - i, i * 2.54, 0)
    text(LOW[i], i * 2.54, ROW - 3.4, pcbnew.F_Fab, 0.8, 90)
    text(UP[i], i * 2.54, 3.4, pcbnew.F_Fab, 0.8, 90)
x0, x1, y0, y1 = -1.27 - 0.6, 23 * 2.54 + 1.27 + 0.6, -1.4, ROW + 1.4      # board is 61 x 17.8 mm
for layer, g in ((pcbnew.F_CrtYd, 0.25), (pcbnew.F_Fab, 0.0)):
    for a in ((x0 - g, y0 - g, x1 + g, y0 - g), (x1 + g, y0 - g, x1 + g, y1 + g), (x1 + g, y1 + g, x0 - g, y1 + g), (x0 - g, y1 + g, x0 - g, y0 - g)):
        line(layer, *a, w=0.05 if layer == pcbnew.F_CrtYd else 0.12)
for a in ((x0, ROW / 2 - 4, x0 - 1.5, ROW / 2 - 4), (x0 - 1.5, ROW / 2 - 4, x0 - 1.5, ROW / 2 + 4), (x0 - 1.5, ROW / 2 + 4, x0, ROW / 2 + 4)):
    line(pcbnew.F_Fab, *a)                                                  # USB connector
text("USB", x0 + 2.2, ROW / 2, pcbnew.F_Fab, 0.9, 90)
fp.Reference().SetPosition(VECTOR2I(FromMM(29), FromMM(ROW / 2 - 1.5))); fp.Reference().SetLayer(pcbnew.F_Fab)
fp.Value().SetPosition(VECTOR2I(FromMM(29), FromMM(ROW / 2 + 1.5))); fp.Value().SetLayer(pcbnew.F_Fab)
save(fp, "Teensy41_Sockets_Milled", "Teensy 4.1 on two 1x24 socket strips, 15.24 mm apart, USB at pad 1 / pad 48 end.")
print("footprints written:", len(os.listdir(OUT)))
