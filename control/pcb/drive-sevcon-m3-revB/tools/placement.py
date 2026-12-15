# Part positions for make_pcb.py: mm, seen from the plain side, origin at the board's top-left corner.
# The isolation gap is bent (see make_pcb.py): beside U5 and U6 at x = XG1, across under U4 at y = GY,
# then down through U1, PS1 and U3 at x = XG2. The logic zone is the top left and a strip down the left
# edge; the battery zone is the right-hand column and everything below the cross stretch.
ROW0 = 16.19                       # U4 pin 1; U4's rows and the PhotoMOS pads share one 2.54 mm ladder
def row(k): return ROW0 + 2.54 * k

# through-hole, fitted from the plain side: ref -> (pad-1 x, y, direction from pad 1 to pad 2)
THT = {
    # logic
    "J62": (29.4, 7.0, "L"),       # from M2 J41, straight above U4: +5V_SAFE and GND drop into the two tracks under the chip
    "J60": (6.0, 30.78, "U"),      # from M1 J11; pin 1 (GND) at the bottom, +5V at the top
    "J65": (17.5, row(6), "D"),    # spare command (optional), level with U4 pins 7 and 8
    "U4": (24.0, ROW0, "D"),       # ULN2003A
    "J61": (12.5, 71.37, "U"),      # from M1 J14 (CAN, optional), level with U3's TXD and RXD pins
    # bridging
    "PS1": (XG2 - 3.81, 54.0, "R"),# pins 1, 2 left of the gap centre, pins 3, 4 right
    # battery: the Sevcon connectors stand right beside the PhotoMOS contacts they serve
    "J63": (60.5, row(0), "D"),    # Sevcon switches, pin for pad with U5 and U6
    "J66": (60.5, 35.2, "U"),      # spare contact (optional)
    "J64": (60.5, 56.0, "D"),      # Sevcon throttle, B1- and CAN; pin 1 level with R4
    "A1": (51.0, 52.0, "L"),       # MCP4725 breakout: VDD at the right, VOUT at the left
    "U2": (39.0, 60.5, "L"),       # LP2950: input nearest PS1
    "C3": (42.5, 60.5, "R"),
    "D1": (39.0, 66.6, "L"),
    "JP1": (45.0, 71.37, "U"),     # CAN terminator link (optional): CANL end at the top
}
# SMD two-pin, copper side: ref -> (centre x, y, "H" or "V", net on the left / top pad)
SMD = {
    "C10": (28.13, 11.0, "H", "GND"),          # across the two tracks that run under U4
    "R22": (39.2, row(1), "H", "/+5V_SAFE"),   # each LED resistor sits on its own row between U4 and the PhotoMOS
    "R21": (39.2, row(3), "H", "/+5V_SAFE"),
    "R20": (39.2, row(5), "H", "/+5V_SAFE"),
    "R23": (39.2, row(7), "H", "/+5V_SAFE"),
    "C4": (18.0, 48.6, "V", "/+3V3"),          # +5V passes between its pads on the way to PS1
    "C1": (20.8, 57.6, "H", "GND"),
    "C7": (16.0, 63.4, "H", "/+3V3"),
    "R7": (16.5, 67.37, "V", "/+3V3"),
    "R3": (35.5, 46.0, "V", "/ISO_SCL"),       # pull-ups: SDA passes between R3's pads
    "R2": (39.5, 47.6, "V", "/ISO_SDA"),
    "C5": (31.0, 49.0, "H", "/ISO_5V"),
    "R4": (55.0, 56.0, "H", "/DAC_OUT"),       # ISO_5V to A1 passes between its pads
    "R5": (56.0, 48.4, "H", "/ISO_GND"),
    "C6": (56.0, 45.6, "H", "/ISO_GND"),
    "C2": (31.4, 57.8, "H", "/ISO_9V"),
    "R1": (33.92, 63.4, "V", "/ISO_9V"),      # straight below U2's input pin
    "C8": (47.6, 59.3, "V", "/ISO_5V"),
    "R6": (48.4, 72.83, "V", "/CAN_TERM"),
}
# SMD chips that bridge the gap, copper side, centred on it
CHIPS = {"U5": (XG1, row(0) + 3.81), "U6": (XG1, row(4) + 3.81), "U1": (XG2, 44.0), "U3": (XG2, 70.1)}
HOLES = {"H1": (4.0, 4.0), "H2": (W - 4.0, 4.0), "H3": (4.0, H - 4.0), "H4": (W - 4.0, H - 4.0)}
