"""Project-local symbols: Mornsun B0509S-1WR3 isolated DC-DC (SIP-4) and a generic MCP4725 breakout.

The breakout's pads are named, not numbered: header order differs between makers.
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

def pin(name, typ, x, y, ang, num):
    return ["pin", typ, "line", ["at", x, y, ang], ["length", 2.54],
            ["name", Q(name), eff()], ["number", Q(num), eff()]]

def sym(name, desc, ds, w, h, pins, hide_numbers=False):
    s = ["symbol", Q(name)]
    if hide_numbers:
        s.append(["pin_numbers", ["hide", "yes"]])
    s += [["pin_names", ["offset", 1.016]], ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
          ["property", Q("Reference"), Q("U"), ["at", 0, h + 2.54, 0], eff()],
          ["property", Q("Value"), Q(name), ["at", 0, -h - 2.54, 0], eff()],
          ["property", Q("Footprint"), Q(""), ["at", 0, 0, 0], eff(True)],
          ["property", Q("Datasheet"), Q(ds), ["at", 0, 0, 0], eff(True)],
          ["property", Q("Description"), Q(desc), ["at", 0, 0, 0], eff(True)],
          ["symbol", Q(name + "_0_1"),
           ["rectangle", ["start", -w, h], ["end", w, -h],
            ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
          ["symbol", Q(name + "_1_1")] + pins]
    return s

dcdc = sym("B0509S-1WR3", "Mornsun isolated DC-DC, 5 V in, 9 V 111 mA out, unregulated, SIP-4",
           "https://www.mornsun-power.com/html/pdf/B0509S-1WR3.html", 7.62, 5.08, [
    pin("+Vin", "power_in", -10.16, 2.54, 0, "2"),
    pin("GND", "power_in", -10.16, -2.54, 0, "1"),
    pin("+Vo", "power_out", 10.16, 2.54, 180, "4"),
    pin("0V", "passive", 10.16, -2.54, 180, "3"),
])
dac = sym("MCP4725_Breakout", "MCP4725 12-bit I2C DAC on a 6-pin breakout (Adafruit 935 or similar)",
          "https://www.adafruit.com/product/935", 7.62, 7.62, [
    pin("VDD", "power_in", -10.16, 5.08, 0, "VDD"),
    pin("SDA", "bidirectional", -10.16, 2.54, 0, "SDA"),
    pin("SCL", "input", -10.16, 0, 0, "SCL"),
    pin("A0", "input", -10.16, -2.54, 0, "A0"),
    pin("GND", "power_in", -10.16, -5.08, 0, "GND"),
    pin("VOUT", "output", 10.16, 5.08, 180, "VOUT"),
], hide_numbers=True)
lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Q("drive_sevcon_gen")],
       ["generator_version", Q("10.0")], dcdc, dac]
open(out + "/drive_sevcon.kicad_sym", "w").write(dump(lib) + "\n")
open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n\t(version 7)\n\t(lib (name "drive_sevcon")(type "KiCad")(uri "${KIPRJMOD}/drive_sevcon.kicad_sym")(options "")(descr "Project parts"))\n)\n')
print("lib written")
