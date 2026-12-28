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
    "J1": (16.2, 9.55, "L"),
    "J533": (38.6, 9.55, "U"),
    "J365": (62.0, 71.2, "R"),
    "J363": (RX, 20.7, "U"),
    "J366": (RX, 30.9, "U"),
    "J364": (RX, 62.0, "U"),
    "D1": (14.6, 16.0, "L"),
    "D2": (14.6, 22.5, "L"),
    "C1": (22.6, 7.0, "R"),
    "C502": (20.2, 19.0, "R"),
    "U2": (8.0, 32.6, "R"),
    "D503": (43.4, 61.6, "L"),
    "D504": (51.0, 54.6, "U"),
    "PS301": (XG - 3.81, 38.5, "R"),
    "U302": (91.7, 38.5, "L"),
    "C303": (95.1, 40.5, "R"),
    "D301": (91.7, 32.8, "L"),
}
MODS = {"U502": (PX, PY, 180)}
SMD = {
    "D3": (20.6, 12.2, "H", "/PGND"),
    "JP503": (30.8, 23.5, "V", "/PGND"),
    "C2": (8.0, 28.4, "H", "/VM"),
    "C3": (15.6, 35.4, "H", "/+5V"),
    "R1": (8.0, 37.4, "V", "/VM"),
    "R2": (13.08, 39.0, "H", "/SUPPLY_SENSE"),
    "JP502": (20.6, 40.8, "V", "/GND_S"),
    "R507": (27.2, 41.4, "V", "/VREF"),
    "C503": (33.6, 40.2, "V", "/BRAKE_CS"),
    "R510": (39.5, 41.8, "H", "/BRAKE_CS"),
    # 3.3 V for the brake side, under the driver, between +5V and the driver's logic row
    "C4": (41.2, 33.0, "V", "/+5V"),
    "C5": (38.0, 37.2, "H", "/+3V3"),
    "JP508": (44.5, 31.6, "V", "/GND_S"),
    # brake logic, left to right as the signals leave To Logic (J2)
    "R515": (13.6, 51.0, "H", "/BRAKE_DIR"),
    "R503": (17.6, 51.3, "V", "/APPLY"),
    "R516": (16.8, 56.0, "H", "/BRAKE_FAULT"),
    "D501": (20.4, 51.8, "V", "/APPLY"),
    "D502": (23.2, 50.1, "V", "/NEUTRAL"),
    "R504": (25.5, 46.3, "V", "/GND_B"),
    "R514": (25.35, 54.2, "H", "/PWM_IN"),
    "R501": (27.6, 51.0, "H", "/BRAKE_PWM"),
    "R517": (28.9, 48.6, "H", "/NEUTRAL"),
    "R502": (29.3, 56.3, "V", "/GND_B"),
    "JP501": (23.48, 58.6, "H", "GND"),
    "R506": (37.2, 61.6, "H", "/OVERRIDE"),
    "R505": (32.4, 61.9, "V", "/OVERRIDE"),
    "C501": (43.1, 54.0, "V", "/+5V"),
    "R513": (43.0, 48.6, "H", "/SLP"),
    "JP507": (47.2, 57.2, "V", "/FLT"),
    "R508": (48.2, 49.2, "H", "/FLT"),
    "R509": (51.8, 49.4, "V", "/+3V3"),
    "JP504": (12.4, 57.4, "V", "/+5V_SAFE"),
    "JP505": (50.0, 68.1, "V", "/+5V"),
    "JP506": (44.0, 68.1, "V", "GND"),
    # Sevcon switches
    "R320": (68.9, 15.6, "H", "/+5V_SAFE_I"),
    "R322": (68.9, 20.7, "H", "/+5V_SAFE_I"),
    "R321": (68.9, 25.8, "H", "/+5V_SAFE_I"),
    "R323": (68.9, 30.9, "H", "/+5V_SAFE_I"),
    "C310": (62.5, 29.5, "V", "/+5V_SAFE_I"),
    # throttle isolator, logic side
    "JP510": (64.0, 36.2, "V", "/GND_K"),
    "C301": (68.0, 37.5, "V", "/+5V_I"),
    "C6": (67.0, 54.4, "V", "/GND_I"),
    "C7": (71.0, 48.6, "V", "/GND_I"),
    "C304": (68.0, 48.6, "V", "/GND_I"),
    "JP509": (65.6, 59.0, "H", "/+5V_I"),
    "R334": (62.0, 66.5, "V", "/SPARE"),
    "R333": (69.4, 65.0, "V", "/PWM_ISO"),
    # battery side
    "C302": (84.1, 42.0, "V", "/ISO_9V"),
    "R301": (85.6, 34.0, "H", "/ISO_9V"),
    "C305": (84.1, 52.0, "V", "/ISO_5V"),
    "R330": (85.9, 47.4, "H", "/THR_RAW"),
    "C330": (89.6, 49.5, "V", "/THR_F1"),
    "R331": (93.3, 47.4, "H", "/THR_F1"),
    "C331": (97.1, 49.5, "V", "/THR_F2"),
    "C332": (83.6, 60.0, "V", "/ISO_5V"),
    "R332": (92.6, 65.5, "H", "/THR_BUF"),
    "C306": (95.1, 69.5, "V", "/THROTTLE"),
    "R305": (92.1, 69.5, "V", "/THROTTLE"),
}

CHIPS = {
    "U501": (36.0, 53.8, "BR", "H"),
    "U1": (38.0, 34.0, "BR", "H"),
    "U3": (70.2, 55.2, "TR", "V"),
    "U304": (61.8, 19.5, "BL", "V"),
    "U305": (XG, 16.9, "BL", "V"),
    "U306": (XG, 27.07, "BL", "V"),
    "U301": (XG, 48.0, "BL", "V"),
    "U307": (90.1, 58.0, "TR", "V"),
}
HOLES = {"H1": (3.7, 3.7), "H2": (W - 3.7, 3.7), "H3": (3.6, H - 3.6), "H4": (W - 3.7, H - 3.7)}
TPS = {
    "TP501": (17.0, 60.8), "TP502": (52.0, 60.6), "TP503": (51.2, 44.0), "TP505": (17.0, 48.1), "TP506": (14.8, 44.6),
    "TP507": (24.0, 27.5), "TP508": (31.8, 7.0), "TP509": (44.5, 10.8), "TP510": (33.7, 10.6),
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
