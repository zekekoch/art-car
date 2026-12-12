# Part positions for make_pcb.py: mm, seen from the plain side, origin at the board's top-left corner.
W, H = 58.0, 47.0
X0 = 2.0     # shift of the whole centre group

# through-hole, fitted from the plain side: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    "J40": (53.0, 17.9, "D"),      # From Core, right edge: SAFE_OK at the top, NEUTRAL at the bottom
    "F1": (46.0, 29.0, "D"),
    "J7": (47.5, 42.0, "L"),       # To Neutral: LOOP_A on the right
    "J42": (14.6, 42.0, "R"),      # To Brake: APPLY on the left
    "D4": (25.5, 40.5, "U"),       # cathodes toward the bottom edge
    "D2": (32.4, 40.5, "U"),
    "D5": (36.9, 40.5, "U"),
    "J9": (42.2, 5.0, "L"),        # To E-stop: LOOP_B on the right
    "Q2": (35.5, 9.0, "L"),        # emitter (LOOP_C) on the right
    "Q1": (21.0, 16.6, "U"),       # emitter (GND) at the bottom
    "J43": (10.5, 23.5, "R"),
    "J41": (5.0, 13.5, "U"),       # To Sevcon Interface: GND at the top
    "D3": (11.94, 5.5, "L"),
    "D1": (18.8, 5.5, "R"),

}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "C3": (38.5, 23.0, "V", "GND"),
    "R4": (42.0, 21.7, "V", "/HEARTBEAT"),
    "R13": (47.5, 15.6, "H", "/+5V_SAFE"),
    "R5": (37.5, 13.8, "V", "/LOOP_C"),
    "R6": (41.5, 13.8, "V", "/LOOP_B"),
    "R1": (45.3, 11.0, "V", "/LOOP_B"),
    "R10": (34.8, 4.6, "H", "/Q2_B"),
    "R9": (30.5, 12.8, "H", "/Q1_C"),
    "R7": (27.5, 16.2, "H", "/Q1_B"),
    "R8": (17.5, 15.2, "V", "/Q1_B"),
    "R2": (24.7, 4.6, "V", "/LOOP_C"),
    "R3": (27.9, 4.4, "V", "/LOOP_C"),
    "R12": (15.3, 5.3, "V", "/SAFE_LED"),
    "R11": (9.5, 15.5, "V", "/+5V_SAFE"),
    "R14": (23.0, 22.6, "V", "/+5V"),
    "R15": (25.5, 34.0, "V", "/APPLY"),
    "R17": (32.4, 34.0, "V", "/HB_DRV"),
    "R18": (36.9, 34.0, "V", "/FLT_DRV"),
    "R16": (42.5, 37.7, "H", "GND"),
}
# SMD chips, copper side: ref -> (centre x, y, corner pin 1 sits at seen from the plain side, "H" or "V" pin rows)
CHIPS = {"U1": (31.0, 23.0, "BR", "H")}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 4.0, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 4.0, H - 4.0)}
FENCE_RECTS = {"/+5V_SAFE": [(17.0, 0.0, 58.0, 3.9)]}                  # net -> rectangles (x0, y0, x1, y1) its copper may not enter
LABEL_SIDE = {}
SHORT = {}
TITLES = [("M2 Safety SMD", W / 2, H - 1.2, pcbnew.F_SilkS), ("COPPER SIDE", W / 2, H - 1.2, pcbnew.B_SilkS)]
