# Part positions for make_pcb.py: mm, seen from the plain side, origin at the board's top-left corner.
#
# M5 sits to the right of Core (M1): Core's To Brake power (J15) and To Brake (J13) are on Core's right edge,
# J15 above J13, J13 with pin 1 at the top. So From Core power (J32) and From Core (J30) run down M5's left
# edge in the same order, J30 with pin 1 at the top, and the flat cable between J13 and J30 neither crosses
# nor twists (control/pcb/CLAUDE.md, Parts and connectors). From Safety (J31) is below them, pin 1 at the
# bottom like Safety's To Brake (J42) on that board's right edge. The actuator's two cables leave from the
# right edge: motor (J33) at the top right, pot (J34) below it.
#
# The Pololu driver (U2) stands on header pins over the middle of the board, power end up. The surface-mount
# parts are on the copper side underneath it; nothing through-hole goes under it.
W, H = 60.0, 63.0
PX, PY = 48.5, 50.44          # U2's VM pin, the right-hand end of its logic row; the power row is 27.94 mm above

# through-hole, fitted from the plain side: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    "J32": (13.4, 14.0, "U"),      # from Core power: GND above VM, as on Core; wires enter from the left edge
    "J30": (6.5, 22.0, "D"),       # from Core: +5V at the top, +3V3_SENS at the bottom
    "J31": (6.5, 50.58, "U"),      # from Safety: APPLY at the bottom, GND at the top
    "J33": (49.8, 10.6, "D"),      # to the actuator motor: wires enter from the right edge, like To actuator pot (J34); pin 1 (BRAKE_M+) above pin 2
    "J34": (55.0, 28.5, "D"),      # to the actuator pot: +3V3_SENS at the top, GND at the bottom
    "C2": (18.4, 22.5, "R"),       # across VM and PGND, left of the driver's power end, + on the left
    "D1": (20.0, 32.2, "D"),       # APPLY into OVERRIDE: cathode (square pad) at the top. Each diode's leads carry
    "D2": (23.0, 32.2, "D"),       # OVERRIDE over the tracks that run from From Core (J30) to the chip
    "D4": (52.4, 50.0, "U"),       # fault LED: cathode (BRAKE_FAULT) at the bottom
}
MODS = {"U2": (PX, PY, 180)}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "R1": (9.8, 31.54, "V", "/BRAKE_PWM"),       # +5V passes between its pads
    "R2": (12.6, 34.26, "V", "GND"),
    "R8": (9.8, 38.73, "V", "/BRAKE_FAULT"),
    "R5": (17.4, 34.2, "V", "/OVERRIDE"),        # +5V passes between its pads
    "C1": (22.2, 37.46, "V", "/+5V"),
    "R3": (9.8, 48.04, "V", "GND"),              # NEUTRAL passes between its pads
    "R4": (13.2, 46.0, "V", "GND"),
    "R7": (28.7, 46.63, "V", "/VREF"),
    "R13": (PX - 10.16, 55.0, "V", "/SLP"),      # BRAKE_FAULT passes between its pads
    "R9": (56.0, 47.46, "H", "/FLT_LED"),
    "R10": (40.0, 28.7, "V", "/BRAKE_CS"),       # BRAKE_POT passes between its pads
    "C3": (43.4, 28.7, "V", "/BRAKE_CS"),        # and between these
    "C4": (46.8, 29.86, "V", "/BRAKE_POT"),
    "R11": (50.2, 29.86, "V", "/BRAKE_POT"),
    "R12": (50.6, 34.4, "V", "/POT_WIPER"),
}
# SMD chips, copper side: ref -> (centre x, y, corner pin 1 sits at seen from the plain side, "H" or "V" pin rows)
CHIPS = {"U1": (32.6, 34.2, "TL", "H")}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 4.0, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 4.0, H - 4.0)}
LINKS_UNDER = {"U2"}              # wire links may run under the driver, which stands 2.5 mm off the board on its header pins
# Wire links placed by hand: (net, one end, the other end), mm on the 0.2 mm grid, a whole number of 0.1 in long.
# tools/route_order.txt names their ends LK1.1, LK1.2, LK2.1 and so on, in this order.
LINKS = [
    ("/NEUTRAL", (22.4, 51.8), (31.0, 42.4)),     # 5 pitches: from the diode end of NEUTRAL, over BRAKE_FAULT and +3V3_SENS, to pin 13
    ("GND", (25.4, 38.2), (28.0, 42.4)),          # 2 pitches: the chip's ground over BRAKE_DIR to the driver's logic ground
    ("GND", (25.4, 38.2), (42.6, 33.8)),          # 7 pitches: on over the chip and PWM_DRV to the pot and current-sense ground
]
FENCE_RECTS = {}                  # net -> rectangles (x0, y0, x1, y1) its copper may not enter
LABEL_SIDE = {"J30": "R", "J31": "R", "J34": "L"}     # which side of the connector its pin names go
SHORT = {"/+5V": "5V", "/+3V3_SENS": "3V3S", "/BRAKE_POT": "POT", "/BRAKE_PWM": "PWM", "/BRAKE_DIR": "DIR",
         "/BRAKE_FAULT": "FLT", "/BRAKE_CS": "CS", "/POT_WIPER": "WIPER", "/APPLY": "APPLY", "/NEUTRAL": "NEUT"}
TITLES = [("M5 Brake rev A", W / 2, H - 1.6, pcbnew.F_SilkS), ("COPPER SIDE", W / 2, H - 1.6, pcbnew.B_SilkS)]
