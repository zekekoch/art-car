"""Write the project-local symbol library, outputs.kicad_sym.

Pololu_G2_24v13  the brake's motor driver (Pololu #2992), as on M5 rev B
B0509S-1WR3      isolated DC-DC, SIP-4 (Murata NME0509SC; Mornsun B0509S-1WR3), as on M3 rev B
AQW210EHA        dual PhotoMOS, cloned from Relay_SolidState:TLP222A-2, as on M3 rev B
ISO7710F         TI one-channel isolator, SOIC-8, output low when its input side has no power
TSR_1-2450       Traco 5 V converter, SIP-3, as on M1
MCP1700_SOT23    Microchip 3.3 V regulator, SOT-23

On the driver, pin "numbers" are the names printed on the driver; the footprint (tools/make_fp.py) names its pads the same
way. GNDL is the ground hole beside VREF on the logic side, where Pololu says the current-limit resistor goes.
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

out = sys.argv[1]
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")

def eff(hide=False):
    e = ["effects", ["font", ["size", 1.27, 1.27]]]
    if hide:
        e.append(["hide", "yes"])
    return e

def pin(name, typ, x, y, ang, num=None):
    return ["pin", typ, "line", ["at", x, y, ang], ["length", 2.54],
            ["name", Q(name), eff()], ["number", Q(num or name), eff(True)]]

pins = [
    pin("VIN", "power_in", 0, 17.78, 270),
    pin("GND", "power_in", 0, -17.78, 90),
    pin("GNDL", "passive", -15.24, -5.08, 0),
    pin("PWM", "input", -15.24, 10.16, 0),
    pin("DIR", "input", -15.24, 7.62, 0),
    pin("SLP", "input", -15.24, 2.54, 0),
    pin("VREF", "passive", -15.24, -2.54, 0),
    pin("3V3", "power_out", -15.24, -7.62, 0),
    pin("VM", "passive", -15.24, -10.16, 0),
    pin("OUTA", "output", 15.24, 10.16, 180),
    pin("OUTB", "output", 15.24, 7.62, 180),
    pin("FLT", "open_collector", 15.24, 0, 180),
    pin("CS", "output", 15.24, -5.08, 180),
]
N = "Pololu_G2_24v13"
sym = ["symbol", Q(N), ["pin_numbers", ["hide", "yes"]], ["pin_names", ["offset", 1.016]], ["exclude_from_sim", "no"],
       ["in_bom", "yes"], ["on_board", "yes"],
       ["property", Q("Reference"), Q("U"), ["at", 0, 21.59, 0], eff()],
       ["property", Q("Value"), Q(N), ["at", 0, -21.59, 0], eff()],
       ["property", Q("Footprint"), Q(""), ["at", 0, 0, 0], eff(True)],
       ["property", Q("Datasheet"), Q("https://www.pololu.com/product/2992"), ["at", 0, 0, 0], eff(True)],
       ["property", Q("Description"), Q("Pololu G2 high-power motor driver 24v13, 6.5-40 V, 13 A continuous"), ["at", 0, 0, 0], eff(True)],
       ["symbol", Q(N + "_0_1"),
        ["rectangle", ["start", -12.7, 15.24], ["end", 12.7, -15.24],
         ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
       ["symbol", Q(N + "_1_1")] + pins]

def npin(name, typ, x, y, ang, num):
    return ["pin", typ, "line", ["at", x, y, ang], ["length", 2.54], ["name", Q(name), eff()], ["number", Q(num), eff()]]

def box(name, desc, ds, w, h, pins, ref="U"):
    return ["symbol", Q(name), ["pin_names", ["offset", 1.016]], ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            ["property", Q("Reference"), Q(ref), ["at", 0, h + 2.54, 0], eff()],
            ["property", Q("Value"), Q(name), ["at", 0, -h - 2.54, 0], eff()],
            ["property", Q("Footprint"), Q(""), ["at", 0, 0, 0], eff(True)],
            ["property", Q("Datasheet"), Q(ds), ["at", 0, 0, 0], eff(True)],
            ["property", Q("Description"), Q(desc), ["at", 0, 0, 0], eff(True)],
            ["symbol", Q(name + "_0_1"),
             ["rectangle", ["start", -w, h], ["end", w, -h],
              ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
            ["symbol", Q(name + "_1_1")] + pins]

dcdc = box("B0509S-1WR3", "Isolated DC-DC, 5 V in, 9 V out, 1 W, SIP-4", "https://www.mornsun-power.com/html/pdf/B0509S-1WR3.html", 7.62, 5.08, [
    npin("+Vin", "power_in", -10.16, 2.54, 0, "2"), npin("GND", "power_in", -10.16, -2.54, 0, "1"),
    npin("+Vo", "power_out", 10.16, 2.54, 180, "4"), npin("0V", "passive", 10.16, -2.54, 180, "3")], ref="PS")
iso = box("ISO7710F", "TI one-channel digital isolator, SOIC-8, default output low", "https://www.ti.com/lit/gpn/iso7710", 7.62, 6.35, [
    npin("VCC1", "power_in", -10.16, 5.08, 0, "1"), npin("IN", "input", -10.16, 0, 0, "2"),
    npin("VCC1", "power_in", -10.16, 2.54, 0, "3"), npin("GND1", "power_in", -10.16, -5.08, 0, "4"),
    npin("GND2", "power_in", 10.16, -5.08, 180, "5"), npin("OUT", "output", 10.16, 0, 180, "6"),
    npin("NC", "no_connect", 10.16, 2.54, 180, "7"), npin("VCC2", "power_in", 10.16, 5.08, 180, "8")])
reg = box("MCP1700_SOT23", "Microchip 250 mA LDO, SOT-23, stable with a 1 uF ceramic", "https://www.microchip.com/en-us/product/MCP1700", 5.08, 3.81, [
    npin("GND", "power_in", 0, -6.35, 90, "1"), npin("VOUT", "power_out", 7.62, 0, 180, "2"), npin("VIN", "power_in", -7.62, 0, 0, "3")])

tsr = box("TSR_1-2450", "Traco non-isolated DC-DC, 6.5 to 36 V in, 5 V 1 A out, SIP-3", "https://www.tracopower.com/products/tsr1.pdf", 7.62, 3.81, [
    npin("+VIN", "power_in", -10.16, 0, 0, "1"), npin("GND", "power_in", 0, -6.35, 90, "2"), npin("+VOUT", "power_out", 10.16, 0, 180, "3")])

def clone(libfile, src, name, props):
    s = copy.deepcopy([x for x in findall(parse(open("%s/%s.kicad_sym" % (SYMDIR, libfile)).read())[0], "symbol") if x[1] == src][0])
    s[1] = Q(name)
    for sub in findall(s, "symbol"):
        sub[1] = Q(sub[1].replace(src + "_", name + "_", 1))
    for p in findall(s, "property"):
        if p[1] in props:
            p[2] = Q(props[p[1]])
    return s
DESC = "Panasonic dual PhotoMOS relay, 2 Form A, 350 V 120 mA, I/O 5000 Vrms, surface-mount DIP-8"
aqw = clone("Relay_SolidState", "TLP222A-2", "AQW210EHA", {
    "Value": "AQW210EHA", "Footprint": "outputs:Panasonic_AQW21xEHA_SMD", "Description": DESC, "ki_description": DESC,
    "Datasheet": "https://industry.panasonic.com/global/en/products/control/relay/photomos/ge/aqw21eh"})

lib = ["kicad_symbol_lib", ["version", "20231120"], ["generator", Q("outputs_gen")],
       ["generator_version", Q("8.0")], sym, dcdc, iso, reg, tsr, aqw]
open(out + "/outputs.kicad_sym", "w").write(dump(lib) + "\n")
open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n\t(version 7)\n\t(lib (name "outputs")(type "KiCad")(uri "${KIPRJMOD}/outputs.kicad_sym")(options "")(descr "Project parts"))\n)\n')
open(out + "/fp-lib-table", "w").write(
    '(fp_lib_table\n\t(version 7)\n\t(lib (name "outputs")(type "KiCad")(uri "${KIPRJMOD}/outputs.pretty")(options "")(descr "Project footprints"))\n)\n')
print("lib written")
