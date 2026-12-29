# Pololu G2 high-power motor driver 24v13 (item 2992) and 18v17 (item 2991), board "md31a", 20.32 x 33.02 mm.
#
# Seen from the driver's component side (the side with the electrolytic capacitor), logic pins at the top and
# the motor and supply pins at the bottom. That is how the driver sits on M5: component side up, its header
# pins soldered into M5 from the plain side, so these positions are also M5's top view.
#
# Hole positions: Pololu's drill guide md31a-drill.dxf (inches; x = 0 is the logic end, y = 0 is the VM side).
# Pin names: the bottom silkscreen in Pololu's dimension diagram of 3 March 2016 (isometric view), mirrored
# to the component side. Zeke supplied both files on 10 December 2026. The names are printed on the driver's
# underside: compare them with docs/populate-top.svg before soldering.
# Zeke's own driver is marked md31c (photos, 11 December 2026): same names in the same order. Its hole
# positions have not been measured against this file.
#
# (name, x mm, y mm, pad size x, pad size y). GNDL is the pair of ground holes beside VREF, printed GND.
POLOLU_W, POLOLU_L = 20.32, 33.02
IN = 25.4
_ROW = ["VM", "3V3", "CS", "FLT", "SLP", "PWM", "DIR", "GNDL"]                # left to right along the logic end
_PWR = ["VIN", "VIN", "OUTA", "OUTA", "OUTB", "OUTB", "GND", "GND"]            # left to right along the power end
POLOLU_PINS = [(n, (0.05 + 0.1 * i) * IN, 0.05 * IN, 1.8, 2.6) for i, n in enumerate(_ROW)]
POLOLU_PINS += [("GNDL", 0.75 * IN, 0.15 * IN, 2.2, 1.8), ("VREF", 0.75 * IN, 0.25 * IN, 2.2, 1.8)]
POLOLU_PINS += [(n, (0.05 + 0.1 * i) * IN, 1.15 * IN, 1.8, 2.6) for i, n in enumerate(_PWR)]
POLOLU_DRILL = 1.0                    # 0.64 mm square header pins; the driver's own holes are 1.02 mm
POLOLU_LABEL = {"GNDL": "GND"}
# holes on the driver that M5 does not use: mounting (2.18 mm), 5 mm terminal holes, capacitor pads
POLOLU_MOUNT = [(0.09 * IN, 0.325 * IN), (0.71 * IN, 0.95 * IN)]
def POLOLU_XY(x, y):
    """Footprint coordinates: origin at the first pin (VM)."""
    return (round(x - POLOLU_PINS[0][1], 3), round(y - POLOLU_PINS[0][2], 3))
