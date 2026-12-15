# Part placement for make_pcb.py: ref -> (pad-1 x, y, direction from pad 1 to pad 2), mm from the top-left
# corner seen from the plain side. Read by make_pcb.py.
THT = {
    # connectors are Molex SL vertical headers. M1 on the left; J40 pin 3 (GND) is level with U1 pin 14
    "J40": (6, 34.42, "D"),
    "R4": (15, 29.34, "D"),
    "R13": (22.16, 24.5, "L"),
    "C3": (33, 44.5, "U"),
    "R16": (62, 62.1, "D"),
    # U1 lies across the board: pins 1-7 along the lower row (west to east), 14-8 along the upper row
    "U1": (39, 47.12, "R"),
    # loop inputs: a row of resistors above U1; +5V_SAFE runs west between their pads to R13
    "R2": (33.92, 18.5, "D"),
    "R5": (39, 18.5, "D"),
    "R6": (44.08, 18.5, "D"),
    "R1": (49.16, 18.5, "D"),
    "J9": (46.6, 7.5, "L"),
    # Q2 and Q1 east of the row
    "Q2": (56, 18.5, "D"),
    "R10": (61, 9.5, "D"),
    "R9": (65, 20.5, "D"),
    "R7": (52, 32, "R"),
    "Q1": (62.5, 37, "R"),
    "R8": (65.04, 40.6, "D"),
    "R3": (55, 4.5, "R"),
    "D1": (72.54, 4.5, "L"),
    "R11": (71, 30.66, "U"),
    "R12": (76, 30.66, "U"),
    "D3": (76, 14, "D"),
    "J7": (17, 71.5, "R"),
    "F1": (11, 56.5, "D"),
    "J41": (86, 36.5, "U"),
    "J43": (73, 43.5, "R"),
    "J42": (86, 60.5, "U"),
    # indicators below U1; +5V and RESET run east between their resistors' pads
    "R18": (36.46, 54.5, "D"),
    "R17": (44.08, 54.5, "D"),
    "R15": (51.7, 54.5, "D"),
    "D5": (33.92, 70.5, "R"),
    "D2": (41.54, 70.5, "R"),
    "D4": (49.16, 70.5, "R"),
    "R14": (59, 58.9, "U"),
}
