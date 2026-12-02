"""Project library for the one-board M3: symbols and the WAGO footprints.

Written in the KiCad 7 file formats (symbol lib 20220914, footprint 20221018) so the
build runs on any KiCad from 7 up; KiCad 8, 9 and 10 read them and upgrade on save.

Symbols:
  B0509S-1WR3        Mornsun isolated DC-DC, SIP-4 (same as rev A)
  MCP4725_Breakout   6-pin MCP4725 breakout, pins numbered in Adafruit 935 order (see README)
  AQW210EHA          cloned from Relay_SolidState:TLP222A-2, same 2 x 1-Form-A DIP-8 pinout (as rev A)
  74HCT08            cloned from 74xx:74LS08, same quad AND2 pinout
Footprints (m3_oneboard.pretty):
  Panasonic_AQW21xEHA_SMD          copied from ../sevcon-photomos-interface (not written here)
  WAGO_2601_1xNN_Horizontal_Milled same pad pattern as M1's (drive-core-m1/tools/make_fp.py)
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

out = sys.argv[1]
NAME = "m3_oneboard"
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")


def eff(hide=False, size=1.27):
    e = ["effects", ["font", ["size", size, size]]]
    if hide:
        e.append("hide")
    return e


def pin(name, typ, x, y, ang, num, length=2.54):
    return ["pin", typ, "line", ["at", x, y, ang], ["length", length],
            ["name", Q(name), eff()], ["number", Q(num), eff()]]


def box(name, desc, ds, w, h, pins, fp="", hide_numbers=False, ref="U"):
    s = ["symbol", Q(name)]
    if hide_numbers:
        s.append(["pin_numbers", "hide"])
    s += [["pin_names", ["offset", 1.016]], ["in_bom", "yes"], ["on_board", "yes"],
          ["property", Q("Reference"), Q(ref), ["at", 0, h + 2.54, 0], eff()],
          ["property", Q("Value"), Q(name), ["at", 0, -h - 2.54, 0], eff()],
          ["property", Q("Footprint"), Q(fp), ["at", 0, 0, 0], eff(True)],
          ["property", Q("Datasheet"), Q(ds), ["at", 0, 0, 0], eff(True)],
          ["property", Q("ki_description"), Q(desc), ["at", 0, 0, 0], eff(True)],
          ["symbol", Q(name + "_0_1"),
           ["rectangle", ["start", -w, h], ["end", w, -h],
            ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
          ["symbol", Q(name + "_1_1")] + pins]
    return s


def clone(libfile, src, name, props):
    lib = parse(open("%s/%s.kicad_sym" % (SYMDIR, libfile)).read())[0]
    s = copy.deepcopy([x for x in findall(lib, "symbol") if x[1] == src][0])
    s[1] = Q(name)
    for sub in findall(s, "symbol"):
        sub[1] = Q(sub[1].replace(src + "_", name + "_", 1))
    for p in findall(s, "property"):
        if p[1] in props:
            p[2] = Q(props.pop(p[1]))
    for k, v in props.items():      # properties the source lacked
        s.insert(5, ["property", Q(k), Q(v), ["at", 0, 0, 0], eff(True)])
    return s


dcdc = box("B0509S-1WR3", "Mornsun isolated DC-DC, 5 V in, 9 V 111 mA out, unregulated, 1500 VDC isolation, SIP-4",
           "https://www.mornsun-power.com/html/pdf/B0509S-1WR3.html", 7.62, 5.08, [
               pin("+Vin", "power_in", -10.16, 2.54, 0, "2"),
               pin("GND", "power_in", -10.16, -2.54, 0, "1"),
               pin("+Vo", "power_out", 10.16, 2.54, 180, "4"),
               pin("0V", "passive", 10.16, -2.54, 180, "3")],
           fp="Converter_DCDC:Converter_DCDC_TRACO_TME_03xxS_05xxS_12xxS_Single_THT", ref="PS")

# Adafruit 935 order as its guide lists the pins. Check the breakout on the car before soldering a socket.
dac = box("MCP4725_Breakout", "MCP4725 12-bit I2C DAC on a 6-pin breakout, pins in Adafruit 935 order: VDD GND SCL SDA A0 VOUT",
          "https://www.adafruit.com/product/935", 7.62, 7.62, [
              pin("VDD", "power_in", -10.16, 5.08, 0, "1"),
              pin("GND", "power_in", -10.16, -5.08, 0, "2"),
              pin("SCL", "input", -10.16, 0, 0, "3"),
              pin("SDA", "bidirectional", -10.16, 2.54, 0, "4"),
              pin("A0", "input", -10.16, -2.54, 0, "5"),
              pin("VOUT", "output", 10.16, 5.08, 180, "6")],
          fp="Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical", ref="A")

aqw = clone("Relay_SolidState", "TLP222A-2", "AQW210EHA", {
    "Value": "AQW210EHA",
    "Footprint": "m3_oneboard:Panasonic_AQW21xEHA_SMD",
    "Datasheet": "https://industry.panasonic.com/global/en/products/control/relay/photomos/ge/aqw21eh",
    "ki_description": "Dual PhotoMOS relay, 2 Form A, 350 V / 120 mA, I/O 5000 Vrms, DIP-8 surface-mount terminal",
    "ki_keywords": "PhotoMOS photorelay solid state relay 2 Form A",
    "ki_fp_filters": "*AQW21*"})

hct = clone("74xx", "74LS08", "74HCT08", {
    "Value": "74HCT08",
    "Footprint": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    "Datasheet": "https://www.ti.com/lit/ds/symlink/sn74hct08.pdf",
    "ki_description": "Quad 2-input AND, HCT (TTL-level inputs, 5 V supply)",
    "ki_keywords": "HCT and2",
    "ki_fp_filters": "SOIC*3.9x8.7mm*P1.27mm*"})

lib = ["kicad_symbol_lib", ["version", 20220914], ["generator", "kicad_symbol_editor"], dcdc, dac, aqw, hct]
open(out + "/%s.kicad_sym" % NAME, "w").write(dump(lib) + "\n")
open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Project parts"))\n)\n'
    % (NAME, NAME))
open(out + "/fp-lib-table", "w").write(
    '(fp_lib_table\n  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.pretty")(options "")(descr "Project footprints"))\n)\n'
    % (NAME, NAME))


# ---------------------------------------------------------------- WAGO 2601 footprints
def fline(x1, y1, x2, y2, layer, w):
    return ["fp_line", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]], ["layer", Q(layer)]]


def wago(n):
    """WAGO 2601-11NN horizontal lever block, pins on 3.5 mm pitch, two solder pins per pole 5 mm apart
    (rear at y=-5, front at y=0). As on M1, each pole is one copper island: a B.Cu strip joins its two pins,
    so both share the lever force on an unplated board. Body outline from M1's 1x04 footprint."""
    name = "WAGO_2601_1x%02d_Horizontal_Milled" % n
    right = 3.5 * (n - 1)
    fp = ["footprint", Q(name), ["version", 20221018], ["generator", "m3_oneboard_gen"], ["layer", Q("F.Cu")],
          ["descr", Q("WAGO 2601-11%02d lever terminal block, %d pole, 3.5 mm pitch, wire entry parallel to the board. "
                      "Each pole is one copper island under both of its pins, for an unplated milled board." % (n, n))],
          ["tags", Q("THT Terminal Block WAGO 2601-11%02d pitch 3.5mm" % n)],
          ["attr", "through_hole"],
          ["fp_text", "reference", Q("REF**"), ["at", right / 2, -10.27], ["layer", Q("F.SilkS")],
           ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]],
          ["fp_text", "value", Q(name), ["at", right / 2, 6.47], ["layer", Q("F.Fab")],
           ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]],
          ["fp_text", "user", Q("${REFERENCE}"), ["at", right / 2, -2.5], ["layer", Q("F.Fab")],
           ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]]]
    x0, x1, y0, y1 = -2.44, right + 2.56, -9.15, 5.35
    fp += [fline(x0, y0, x1, y0, "F.Fab", 0.1), fline(x1, y0, x1, y1, "F.Fab", 0.1),
           fline(x1, y1, -0.44, y1, "F.Fab", 0.1), fline(-0.44, y1, x0, 3.35, "F.Fab", 0.1),
           fline(x0, 3.35, x0, y0, "F.Fab", 0.1)]
    fp += [fline(x0 - 0.12, y0 - 0.12, x1 + 0.12, y0 - 0.12, "F.SilkS", 0.12),
           fline(x1 + 0.12, y0 - 0.12, x1 + 0.12, y1 + 0.12, "F.SilkS", 0.12),
           fline(x0 - 0.12, y0 - 0.12, x0 - 0.12, y1 + 0.12, "F.SilkS", 0.12)]
    fp.append(["fp_rect", ["start", -2.94, -9.65], ["end", right + 3.06, 5.85],
               ["stroke", ["width", 0.05], ["type", "solid"]], ["fill", "none"], ["layer", Q("F.CrtYd")]])
    for k in range(n):
        x = 3.5 * k
        shape = "rect" if k == 0 else "oval"
        for y in (-5, 0):
            fp.append(["pad", Q(str(k + 1)), "thru_hole", shape, ["at", x, y], ["size", 2.6, 2.8], ["drill", 1.2],
                       ["layers", Q("*.Cu"), Q("*.Mask")]])
        fp.append(["pad", Q(str(k + 1)), "smd", "rect", ["at", x, -2.5], ["size", 2.6, 5], ["layers", Q("B.Cu")]])
    fp.append(["model", Q("${KICAD7_3DMODEL_DIR}/TerminalBlock_WAGO.3dshapes/TerminalBlock_WAGO_2601-11%02d_1x%02d_P3.50mm_Horizontal.wrl" % (n, n)),
               ["offset", ["xyz", 0, 0, 0]], ["scale", ["xyz", 1, 1, 1]], ["rotate", ["xyz", 0, 0, 0]]])
    open(out + "/%s.pretty/%s.kicad_mod" % (NAME, name), "w").write(dump(fp) + "\n")


os.makedirs(out + "/%s.pretty" % NAME, exist_ok=True)
for n in (2, 3, 4, 6, 8):
    wago(n)
print("lib written")
