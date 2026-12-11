"""Write the project-local symbol library: Pololu G2 high-power motor driver 24v13 (#2992).

Pin "numbers" are the names printed on the driver; the footprint (tools/make_fp.py) names its pads the same
way. GNDL is the ground hole beside VREF on the logic side, where Pololu says the current-limit resistor goes.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

out = sys.argv[1]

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
lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Q("drive_brake_gen")],
       ["generator_version", Q("10.0")], sym]
open(out + "/drive_brake.kicad_sym", "w").write(dump(lib) + "\n")
open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n\t(version 7)\n\t(lib (name "drive_brake")(type "KiCad")(uri "${KIPRJMOD}/drive_brake.kicad_sym")(options "")(descr "Project parts"))\n)\n')
print("lib written")
