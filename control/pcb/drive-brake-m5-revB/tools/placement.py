# Part positions for make_pcb.py: mm, seen from the plain side, origin at the board's top-left corner.
#
# M5 sits to the right of Core (M1): Core's To Brake power (J15) and To Brake (J13) are on Core's right edge,
# J15 above J13, J13 with pin 1 at the top. So From Core power (J32) and From Core (J30) run down M5's left
# edge in the same order, J30 with pin 1 at the top, and the flat cable between J13 and J30 neither crosses
# nor twists (control/pcb/CLAUDE.md, Parts and connectors). From Safety (J31) is below them, pin 1 at the
# bottom like Safety's To Brake (J42) on that board's right edge. To actuator motor (J33) is at the top right,
# its wires entering from the right edge; To actuator pot (J34) is at the bottom, below the driver.
#
# The Pololu driver (U2) stands on header sockets over the right of the board, power end up. The surface-mount
# parts are on the copper side; nothing through-hole goes under the driver, and rev B has no wire links.
#
# Rev B is 54 mm wide (rev A: 60): To actuator pot (J34) moved from the right edge to the bottom, and its two
# tracks run down the right edge past the driver's VM pin.
W, H = 54.0, 66.0
PX, PY = 50.5, 50.44          # U2's VM pin, the right-hand end of its logic row; the power row is 27.94 mm above

# through-hole, fitted from the plain side: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    "J32": (13.4, 14.0, "U"),      # from Core power: GND above VM, as on Core; wires enter from the left edge
    "J30": (6.5, 22.0, "D"),       # from Core: +5V at the top, +3V3_SENS at the bottom
    "J31": (6.5, 50.58, "U"),      # from Safety: APPLY at the bottom, GND at the top
    "J33": (43.8, 10.6, "D"),      # to the actuator motor: wires enter from the right edge; pin 1 (BRAKE_M+) above pin 2
    "J34": (39.52, 60.6, "R"),     # to the actuator pot: +3V3_SENS on the left, GND_S on the right
    "C2": (18.4, 22.5, "R"),       # across VM and PGND, left of the driver's power end, + on the left
    "D1": (15.3, 32.6, "D"),       # APPLY into OVERRIDE: cathode (square pad) at the top. Each diode's leads carry
    "D2": (28.0, 32.6, "D"),       # its net over the tracks that run from From Core (J30) to the chip
    "D3": (24.8, 38.94, "U"),       # override LED: cathode (GND) at the bottom
    "D4": (21.0, 53.4, "R"),       # fault LED: cathode (BRAKE_FAULT) on the left
}
MODS = {"U2": (PX, PY, 180)}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "R1": (9.8, 31.54, "V", "/BRAKE_PWM"),       # +5V passes between its pads
    "R2": (14.6, 37.46, "V", "GND"),
    "R14": (22.6, 30.4, "H", "/BRAKE_PWM"),
    "R5": (19.2, 34.6, "V", "/OVERRIDE"),       # +5V passes between its pads
    "R6": (22.4, 34.6, "V", "/OVERRIDE"),       # and between these
    "R15": (19.2, 40.0, "H", "/BRAKE_DIR"),      # GND passes between its pads on its way down to JP1
    "C1": (28.3, 36.9, "V", "/+5V"),             # beside U1's supply pin (16)
    "R8": (13.6, 43.26, "V", "/BRAKE_FAULT"),
    "R3": (9.9, 48.04, "V", "GND"),              # NEUTRAL passes between its pads
    "JP1": (18.2, 48.04, "H", "/NEUTRAL"),       # +3V3_SENS, BRAKE_FAULT and GND pass between its pads
    "R4": (24.4, 49.14, "V", "/NEUTRAL_B"),
    "R7": (30.7, 47.03, "V", "/VREF"),
    "R9": (25.6, 55.4, "V", "/FLT_LED"),         # BRAKE_FAULT passes between its pads
    "R13": (PX - 10.16, 55.4, "V", "/SLP"),      # and between these
    "JP2": (43.55, 35.0, "H", "GND"),             # PWM_DRV and CS_RAW pass between its pads
    "R10": (43.8, 28.7, "V", "/BRAKE_CS"),       # BRAKE_POT passes between its pads
    "C3": (47.1, 28.7, "V", "/BRAKE_CS"),        # and between these
    "C4": (50.4, 30.06, "V", "/BRAKE_POT"),
    "R11": (44.6, 57.2, "H", "/POT_WIPER"),      # GND_S passes between its pads to J34 pin 3
    "R12": (43.33, 63.6, "H", "/POT_WIPER"),     # under J34 pins 2 and 3
}
# SMD chips, copper side: ref -> (centre x, y, corner pin 1 sits at seen from the plain side, "H" or "V" pin rows)
CHIPS = {"U1": (34.6, 34.8, "TL", "H")}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 3.6, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 3.6, H - 4.0)}     # 44.4 x 57 mm between centres
# Test pins, fitted from the plain side: ref -> (x, y). Each keeps 2.6 mm square clear on the plain side for
# the 1x1 jumper-wire housing that caps it.
TPS = {
    "TP1": (26.6, 50.6),       # GND
    "TP2": (11.4, 22.0),       # +5V
    "TP3": (20.6, 57.4),       # +3V3_SENS
    "TP4": (11.4, 27.0),       # BRAKE_POT
    "TP5": (12.8, 52.8),       # APPLY
    "TP6": (12.8, 48.0),       # NEUTRAL
    "TP7": (22.6, 14.0),       # VM
    "TP8": (22.6, 10.6),       # PGND
    "TP9": (35.6, 10.6),       # BRAKE_M+
    "TP10": (36.0, 15.0),      # BRAKE_M-
}
LINKS_UNDER = set()
LINKS = []                        # rev B has no wire links: JP1 and JP2 (0 ohm, copper side) do their job
FENCE_RECTS = {}                  # net -> rectangles (x0, y0, x1, y1) its copper may not enter
LABEL_SIDE = {"J30": "R", "J31": "R"}     # which side of the connector its pin names go
SHORT = {"/+5V": "5V", "/+3V3_SENS": "3V3S", "/BRAKE_POT": "POT", "/BRAKE_PWM": "PWM", "/BRAKE_DIR": "DIR",
         "/BRAKE_FAULT": "FLT", "/BRAKE_CS": "CS", "/POT_WIPER": "WIPER", "/APPLY": "APPLY", "/NEUTRAL": "NEUT",
         "/GND_S": "GND", "/BRAKE_M+": "M+", "/BRAKE_M-": "M-"}
TITLES = [("M5 Brake rev B", 19.0, H - 1.6, pcbnew.F_SilkS), ("COPPER SIDE", 19.0, H - 1.6, pcbnew.B_SilkS)]
