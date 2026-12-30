"""Where everything on the Outputs board goes. make_pcb.py runs this file; positions are mm from the board's top left
corner, seen from the part side.

THT, SMD, TPS and HOLES give a part's centre and which way it lies: for a through-hole part the side its pin row runs
towards, for a surface-mount part "H" or "V" and the net of its left or upper pad. CHIPS give the corner pin 1 is at
and which way the pin rows run. Left to right: To Logic (J2), power along the top, the Pololu driver with the brake
logic below it, the Sevcon group, the 4 mm isolation gap, the battery side.
"""
W, H = 104.0, 75.0
XG, GAP = 77.8, 4.0           # the isolation gap: a straight band, top to bottom, centred on XG
PX, PY = 47.6, 44.94          # U502's VM pin, the right-hand end of its logic row; the power row is 27.94 mm above
RX = W - 4.85                 # the pins of the connectors on the right edge

THT = {
    "J2": (5.6, 42.11, "R"),
    "J1": (14.6, 9.55, "L"),
    "J533": (41.25, 9.55, "U"),           # M+ drops straight onto the driver's OUTA pins
    "J365": (59.5, 70.4, "R"),
    "J363": (RX, 25.8, "U"),              # the four contacts line up with U305 and U306; the throttle is the pin below them
    "J366": (RX, 34.6, "U"),
    "J364": (RX, 62.45, "U"),
    "D1": (15.0, 16.0, "L"),
    "D2": (15.0, 22.6, "L"),
    "C1": (20.8, 7.3, "R"),
    "C502": (20.5, 19.75, "R"),
    "U2": (8.14, 32.6, "R"),
    "D503": (41.54, 66.32, "L"),
    "D504": (46.06, 53.4, "R"),
    "PS301": (XG - 3.81, 39.5, "R"),
    "U302": (91.7, 39.5, "L"),
    "C303": (96.0, 39.5, "D"),
    "D301": (89.16, 35.6, "U"),
}
MODS = {"U502": (PX, PY, 180)}
SMD = {
    "D3": (18.35, 12.2, "H", "/PGND"),
    "JP503": (31.1, 23.5, "V", "/PGND"),
    "C2": (9.41, 28.4, "H", "/VM"),
    "C3": (12.9, 35.5, "H", "/GND_S"),
    "R1": (8.14, 39.0, "V", "/VM"),
    "R2": (11.44, 39.0, "V", "/GND_S"),
    "JP502": (21.0, 37.0, "V", "/GND_S"),
    "R507": (26.5, 41.13, "V", "/VREF"),
    "C503": (33.1, 41.13, "V", "/BRAKE_CS"),
    "R510": (42.52, 40.7, "V", "/BRAKE_CS"),
    # 3.3 V for the brake side, under the driver, between +5V and the driver's logic row
    "C4": (41.5, 33.26, "V", "/+5V"),
    "C5": (38.0, 36.0, "H", "/+3V3"),
    "JP508": (45.0, 31.5, "V", "/GND_S"),
    # brake logic, left to right as the signals leave To Logic (J2)
    "JP504": (12.35, 56.0, "V", "/+5V_SAFE"),
    "R515": (16.6, 51.2, "H", "/BRAKE_DIR"),
    "R503": (16.6, 54.86, "V", "/APPLY"),
    "R504": (17.3, 45.73, "V", "/GND_B"),
    "R501": (14.0, 46.94, "V", "/GND_B"),
    "D502": (22.4, 48.84, "V", "/NEUTRAL"),
    "D501": (20.95, 53.5, "H", "/APPLY"),
    "R516": (19.3, 60.0, "V", "/BRAKE_FAULT"),
    "R514": (25.2, 49.9, "V", "/BRAKE_PWM"),
    "R517": (28.9, 47.7, "H", "/NEUTRAL"),
    "R502": (27.16, 57.3, "H", "/DIR_IN"),
    "JP501": (29.5, 62.9, "V", "/GND_B"),
    "R505": (33.0, 64.86, "V", "/OVERRIDE"),
    "R506": (36.3, 64.86, "V", "/OVERRIDE"),
    "C501": (42.2, 53.36, "V", "/+5V"),
    "R513": (41.9, 48.75, "V", "/+3V3"),
    "R508": (45.2, 48.75, "V", "/+3V3"),
    "R509": (48.5, 48.75, "V", "/+3V3"),
    "JP507": (47.0, 59.2, "V", "/FLT"),
    # over the signals that run up to U304
    "JP506": (55.4, 36.2, "H", "/GND_S"),
    "JP505": (55.4, 41.2, "H", "/+5V"),
    # Sevcon switches: each resistor in line with its PhotoMOS pin
    "R320": (69.2, 15.63, "H", "/+5V_SAFE_I"),
    "R322": (69.2, 20.71, "H", "/+5V_SAFE_I"),
    "R321": (69.2, 25.8, "H", "/+5V_SAFE_I"),
    "R323": (69.2, 30.88, "H", "/+5V_SAFE_I"),
    "C310": (61.6, 30.88, "H", "/GND_I"),
    # throttle isolator, logic side
    "C301": (67.3, 39.74, "V", "/GND_I"),
    "JP510": (62.1, 41.2, "V", "/GND_I"),
    "JP509": (70.2, 41.2, "V", "/GND_I"),
    "C6": (63.5, 49.9, "H", "/GND_K"),
    "C7": (69.4, 46.0, "V", "/GND_U3"),
    "C304": (72.7, 46.0, "V", "/GND_U3"),
    "R333": (72.0, 52.5, "V", "/PWM_ISO"),
    "R334": (59.5, 64.46, "V", "/SPARE"),
    # battery side: the supply along one row, the throttle filter along another
    "C302": (84.1, 40.96, "V", "/ISO_9V"),
    "R301": (86.62, 34.33, "V", "/PWR_LED"),
    "R330": (85.2, 47.36, "H", "/THR_RAW"),
    "C330": (89.1, 48.82, "V", "/THR_F1"),
    "R331": (92.95, 47.36, "H", "/THR_F1"),
    "C331": (96.8, 48.82, "V", "/THR_F2"),
    "C305": (85.2, 51.37, "V", "/ISO_5V"),
    "C332": (84.3, 58.0, "V", "/ISO_5V"),
    # the throttle output, at its connector pin. ISO_GND's rail passes between R332's pads
    "R332": (101.0, 27.8, "H", "/THROTTLE"),
    "C306": (95.6, 27.93, "V", "/THROTTLE"),
    "R305": (92.4, 27.93, "V", "/THROTTLE"),
}

CHIPS = {
    "U501": (35.53, 54.6, "BR", "H"),
    "U1": (38.0, 32.44, "BR", "H"),
    "U3": (65.44, 46.41, "TR", "V"),
    "U304": (61.8, 20.075, "BL", "V"),
    "U305": (XG, 16.9, "BL", "V"),
    "U306": (XG, 27.07, "BL", "V"),
    "U301": (XG, 48.0, "BL", "V"),
    "U307": (90.1, 58.0, "TR", "V"),
}
HOLES = {"H1": (3.7, 3.7), "H2": (W - 3.7, 3.7), "H3": (3.6, H - 3.6), "H4": (W - 3.7, H - 3.7)}
TPS = {
    "TP501": (21.0, 67.0), "TP502": (51.2, 57.8), "TP503": (50.6, 44.4), "TP505": (20.0, 56.2), "TP506": (22.4, 45.1),
    "TP507": (25.5, 26.6), "TP508": (31.1, 9.55), "TP509": (46.0, 9.55), "TP510": (36.17, 9.55),
}
LINKS_UNDER = set()
LINKS = []
# Copper laid by hand: (net, points, width). The first point is a pad of J2; the router goes on from the last.
def _j2(n, end):
    y = 42.11 + 2.54 * ((n - 1) // 2)
    return [(5.6, y), (5.6, y + 1.27), (end[0] - 0.2, y + 1.27), end]
FIXED = [("/BRAKE_CS", "J2.3", _j2(3, (10.4, 46.0)), 0.4), ("/BRAKE_PWM", "J2.5", _j2(5, (10.4, 48.4)), 0.4),
         ("/BRAKE_DIR", "J2.7", _j2(7, (10.4, 51.0)), 0.4), ("/BRAKE_FAULT", "J2.9", _j2(9, (10.0, 53.6)), 0.4)]
BRIDGE = {"U305", "U306", "U301", "PS301"}      # the only parts that cross the gap
PS_BAND = 3.6                 # beside PS301 the gap is only the space between its pins 2 and 3
FENCE_RECTS = {}
LABEL_SIDE = {"J2": "R"}
SHORT = {"/+5V": "5V", "/+5V_SAFE": "5V SAFE", "/THROTTLE_PWM": "THR", "/SUPPLY_SENSE": "SENSE", "/BRAKE_PWM": "PWM", "/BRAKE_DIR": "DIR",
         "/BRAKE_FAULT": "FLT", "/BRAKE_CS": "CS", "/NEUTRAL": "NEUT", "/BRAKE_M+": "M+", "/BRAKE_M-": "M-"}
TITLES = [("Outputs rev A", 20.0, H - 1.6, pcbnew.F_SilkS), ("COPPER SIDE", 20.0, H - 1.6, pcbnew.B_SilkS)]
