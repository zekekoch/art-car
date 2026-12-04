# Part positions for make_pcb.py: mm, seen from the plain side, origin at the board's top-left corner.
# From Core (J20) runs down the left edge, To CL86T (J3) and To angle pot (J4) down the right edge.
W, H = 70.0, 58.0

# through-hole, fitted from the plain side: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    "J20": (6.5, 12.0, "D"),       # from Core; STEP at the top, +3V3_SENS at the bottom
    "J3": (61.5, 16.0, "D"),       # to the CL86T; +5V_DRV at the top, GND at the bottom
    "J4": (61.5, 47.5, "U"),       # to the angle pot; +3V3_SENS at the bottom, GND at the top
    "F1": (35.0, 9.8, "U"),        # +5V below, +5V_DRV above: STEP runs between the two pads
    "D1": (55.4, 30.0, "L"),       # alarm LED beside To CL86T (J3), cathode on the right
    "D2": (55.4, 36.5, "L"),       # in-position LED, cathode on the right
}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "R1": (25.0, 8.76, "V", "/STEP"),
    "R2": (13.0, 13.96, "V", "/DIR"),
    "R3": (17.0, 15.62, "V", "/+3V3"),
    "C1": (30.0, 13.0, "H", "/+5V"),
    "R4": (46.5, 29.5, "V", "/ALARM_IN"),
    "R5": (40.0, 27.0, "H", "/ALARM"),
    "C2": (30.0, 28.6, "V", "/ALARM"),
    "R6": (50.2, 31.0, "V", "/ALARM_LED"),
    "R7": (46.5, 37.5, "V", "/+3V3"),
    "R8": (36.0, 32.0, "H", "/INPOS"),
    "C3": (16.0, 23.62, "V", "/INPOS"),
    "R9": (50.2, 36.0, "V", "/+3V3"),
    "R10": (32.0, 46.0, "H", "/STEER_POT"),
    "C4": (22.0, 41.0, "V", "GND"),
    "R11": (50.0, 46.0, "V", "GND"),
}
# SMD chips, copper side: ref -> (centre x, y, corner pin 1 sits at seen from the plain side, "H" or "V" pin rows)
CHIPS = {"U1": (34.0, 20.0, "TR", "V")}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 4.0, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 4.0, H - 4.0)}
FENCE_RECTS = {}                  # net -> rectangles (x0, y0, x1, y1) its copper may not enter
LABEL_SIDE = {"J20": "R", "J3": "R", "J4": "R"}     # which side of the connector its pin names go
SHORT = {"/+5V": "5V", "/+3V3": "3V3", "/+3V3_SENS": "3V3S", "/STEER_POT": "POT", "/+5V_DRV": "5VD",
         "/STEP_N": "PUL-", "/DIR_N": "DIR-", "/ENA_N": "ENA-", "/ALARM_IN": "ALM", "/INPOS_IN": "PEND",
         "/POT_WIPER": "WIPER", "/ALARM": "ALARM", "/INPOS": "INPOS"}
TITLES = [("M4 Steering rev A", W / 2, H - 1.6, pcbnew.F_SilkS), ("COPPER SIDE", W / 2, H - 1.6, pcbnew.B_SilkS)]
