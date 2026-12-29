"""Write the project-local symbol library: Teensy 4.1 (48 edge pins)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

out = sys.argv[1]

def eff(hide=False):
    e = ["effects", ["font", ["size", 1.27, 1.27]]]
    if hide:
        e.append(["hide", "yes"])
    return e

# Edge pins as printed on the PJRC pinout card, USB connector at the top.
# Numbered DIP-style: 1-24 down the left row, 25-48 up the right row.
LEFT = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "3V3",
        "24", "25", "26", "27", "28", "29", "30", "31", "32"]
RIGHT_TOP_DOWN = ["VIN", "GND", "3V3", "23", "22", "21/A7", "20/A6", "19/SCL", "18/SDA", "17/A3", "16/A2",
                  "15/A1", "14/A0", "13", "GND", "41", "40", "39", "38", "37", "36", "35", "34", "33"]
assert len(LEFT) == 24 and len(RIGHT_TOP_DOWN) == 24

def ptype(name, first_3v3):
    if name in ("GND", "VIN"):
        return "power_in"
    if name == "3V3":
        return "power_out" if first_3v3 else "passive"
    return "bidirectional"

pins = []
seen_3v3 = False
for i, name in enumerate(LEFT):
    t = ptype(name, not seen_3v3)
    seen_3v3 = seen_3v3 or name == "3V3"
    pins.append(["pin", t, "line", ["at", -17.78, 29.21 - 2.54 * i, 0], ["length", 2.54],
                 ["name", Q(name), eff()], ["number", Q(str(i + 1)), eff()]])
for i, name in enumerate(RIGHT_TOP_DOWN):
    t = ptype(name, not seen_3v3)
    seen_3v3 = seen_3v3 or name == "3V3"
    pins.append(["pin", t, "line", ["at", 17.78, 29.21 - 2.54 * i, 180], ["length", 2.54],
                 ["name", Q(name), eff()], ["number", Q(str(48 - i)), eff()]])

sym = ["symbol", Q("Teensy4.1"), ["pin_names", ["offset", 1.016]], ["exclude_from_sim", "no"],
       ["in_bom", "yes"], ["on_board", "yes"],
       ["property", Q("Reference"), Q("U"), ["at", 0, 34.29, 0], eff()],
       ["property", Q("Value"), Q("Teensy4.1"), ["at", 0, -34.29, 0], eff()],
       ["property", Q("Footprint"), Q(""), ["at", 0, 0, 0], eff(True)],
       ["property", Q("Datasheet"), Q("https://www.pjrc.com/store/teensy41.html"), ["at", 0, 0, 0], eff(True)],
       ["property", Q("Description"), Q("PJRC Teensy 4.1, 48 edge pins, 3.3 V I/O (not 5 V tolerant)"), ["at", 0, 0, 0], eff(True)],
       ["symbol", Q("Teensy4.1_0_1"),
        ["rectangle", ["start", -15.24, 31.75], ["end", 15.24, -31.75],
         ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
       ["symbol", Q("Teensy4.1_1_1")] + pins]
lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Q("drive_logic_gen")],
       ["generator_version", Q("10.0")], sym]
open(out + "/drive_logic.kicad_sym", "w").write(dump(lib) + "\n")
open(out + "/sym-lib-table", "w").write(
    '(sym_lib_table\n\t(version 7)\n\t(lib (name "drive_logic")(type "KiCad")(uri "${KIPRJMOD}/drive_logic.kicad_sym")(options "")(descr "Project parts"))\n)\n')
print("lib written")
