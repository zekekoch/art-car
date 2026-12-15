"""Write the project-local symbol and footprint libraries."""
import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

out = sys.argv[1]
os.makedirs(out + "/sevcon_interface.pretty", exist_ok=True)

# ---------- symbol: AQW210EHA, cloned from Relay_SolidState:TLP222A-2 (same 2x 1-Form-A DIP-8 pinout) ----------
lib = parse(open(os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols") + "/Relay_SolidState.kicad_sym").read())[0]
src = [s for s in findall(lib, "symbol") if s[1] == "TLP222A-2"][0]
sym = copy.deepcopy(src)
sym[1] = Q("AQW210EHA")
for sub in findall(sym, "symbol"):
    sub[1] = Q(sub[1].replace("TLP222A-2", "AQW210EHA"))
props = {
    "Value": "AQW210EHA",
    "Footprint": "sevcon_interface:Panasonic_AQW21xEHA_SMD",
    "Datasheet": "https://industry.panasonic.com/global/en/products/control/relay/photomos/ge/aqw21eh",
    "Description": "Dual PhotoMOS relay, 2 Form A, 350 V / 120 mA, I/O 5000 Vrms, DIP-8 surface-mount terminal",
    "ki_keywords": "PhotoMOS photorelay solid state relay 2 Form A",
    "ki_fp_filters": "*AQW21*",
}
for p in findall(sym, "property"):
    if p[1] in props:
        p[2] = Q(props[p[1]])
sl = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Q("sevcon_interface_gen")],
      ["generator_version", Q("10.0")], sym]
open(out + "/sevcon_interface.kicad_sym", "w").write(dump(sl) + "\n")

# ---------- footprint: Panasonic AQW21xEHA surface-mount terminal, recommended mounting pad ----------
# Datasheet ASCTB53E (2026.1), "Recommended mounting pad (TOP VIEW)": pad 1.5 x 1.9 mm,
# 2.54 mm pitch, 8.3 mm across the outer pad edges. Here the inner edge is kept (2.25 mm from
# centre) and each pad is lengthened outward to 2.4 mm (outer edge 4.65 mm from centre), so the
# lead toe has margin and there is room for a soldering iron.
def line(x1, y1, x2, y2, layer, w):
    return ["fp_line", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]], ["layer", Q(layer)]]
def prop(name, val, x, y, layer, hide=False):
    p = ["property", Q(name), Q(val), ["at", x, y, 0], ["layer", Q(layer)]]
    if hide: p.append(["hide", "yes"])
    p.append(["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]])
    return p

fp = ["footprint", Q("Panasonic_AQW21xEHA_SMD"), ["version", "20260206"], ["generator", Q("sevcon_interface_gen")],
      ["layer", Q("F.Cu")],
      ["descr", Q("Panasonic PhotoMOS GE DIP8 2 Form A (AQW21xEHA), surface-mount terminal. Based on Panasonic's "
                  "recommended mounting pad (1.5 x 1.9 mm, pitch 2.54 mm, 8.3 mm over outer edges; ASCTB53E 2026.1), "
                  "lengthened outward to 1.5 x 2.4 mm for hand soldering. Keep LED-side copper out from under the package.")],
      ["tags", Q("PhotoMOS AQW210EHA AQW212EHA AQW214EHA AQW216EHA SMD DIP-8")],
      prop("Reference", "REF**", 0, -6.3, "F.SilkS"),
      prop("Value", "Panasonic_AQW21xEHA_SMD", 0, 6.3, "F.Fab"),
      ["attr", "smd"]]
bx, by = 3.2, 4.93          # body half-width (6.4) and half-length (9.86)
# fab body with pin-1 chamfer
fp += [line(-bx + 1, -by, bx, -by, "F.Fab", 0.1), line(bx, -by, bx, by, "F.Fab", 0.1),
       line(bx, by, -bx, by, "F.Fab", 0.1), line(-bx, by, -bx, -by + 1, "F.Fab", 0.1),
       line(-bx, -by + 1, -bx + 1, -by, "F.Fab", 0.1)]
# silk: body ends only (sides are covered by pads), plus pin-1 mark
sy = by + 0.12
fp += [line(-2.0, -sy, 2.0, -sy, "F.SilkS", 0.12), line(-2.0, sy, 2.0, sy, "F.SilkS", 0.12),
       line(-4.85, -4.6, -4.85, -3.0, "F.SilkS", 0.12)]
# courtyard
fp.append(["fp_rect", ["start", -4.9, -5.25], ["end", 4.9, 5.25],
           ["stroke", ["width", 0.05], ["type", "solid"]], ["fill", "no"], ["layer", Q("F.CrtYd")]])
fp.append(["fp_text", "user", Q("${REFERENCE}"), ["at", 0, 0, 90], ["layer", Q("F.Fab")],
           ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]])
row = 3.45
for n in range(1, 9):
    if n <= 4:
        x, y = -row, -3.81 + (n - 1) * 2.54
    else:
        x, y = row, 3.81 - (n - 5) * 2.54
    fp.append(["pad", Q(str(n)), "smd", "roundrect", ["at", x, y], ["size", 2.4, 1.5],
               ["layers", Q("F.Cu"), Q("F.Mask"), Q("F.Paste")], ["roundrect_rratio", 0.15]])
fp.append(["model", Q("${KICAD10_3DMODEL_DIR}/Package_DIP.3dshapes/SMDIP-8_W7.62mm.step"),
           ["offset", ["xyz", 0, 0, 0]], ["scale", ["xyz", 1, 1, 1]], ["rotate", ["xyz", 0, 0, 0]]])
open(out + "/sevcon_interface.pretty/Panasonic_AQW21xEHA_SMD.kicad_mod", "w").write(dump(fp) + "\n")

# ---------- Micro-Fit 3.0 vertical headers with bigger rings for unplated (milled) holes ----------
for n in (6, 8):
    base = "Molex_Micro-Fit_3.0_43650-0%d15_1x0%d_P3.00mm_Vertical" % (n, n)
    f = parse(open(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints") + "/Connector_Molex.pretty/%s.kicad_mod" % base).read())[0]
    f[1] = Q(base + "_MilledPads")
    d = find(f, "descr")
    d[1] = Q(d[1] + " Pads enlarged to 2.0 x 2.6 mm for unplated holes on a milled single-sided board.")
    for e in f:
        if isinstance(e, list) and e and e[0] == "property" and e[1] == "Value":
            e[2] = Q(base + "_MilledPads")
    for pad in findall(f, "pad"):
        if pad[1]:
            sz = find(pad, "size"); sz[1], sz[2] = "2.0", "2.6"
    open(out + "/sevcon_interface.pretty/%s_MilledPads.kicad_mod" % base, "w").write(dump(f) + "\n")

open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n\t(version 7)\n\t(lib (name "sevcon_interface")(type "KiCad")(uri "${KIPRJMOD}/sevcon_interface.kicad_sym")(options "")(descr "Project parts"))\n)\n')
open(out + "/fp-lib-table", "w").write(
    '(fp_lib_table\n\t(version 7)\n\t(lib (name "sevcon_interface")(type "KiCad")(uri "${KIPRJMOD}/sevcon_interface.pretty")(options "")(descr "Project footprints"))\n)\n')
print("libs written")
