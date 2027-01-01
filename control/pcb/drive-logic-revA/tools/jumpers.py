# 0 ohm jumpers on the copper side, in place of wire links. Each one joins two halves of a net and carries it over
# the tracks that pass between its pads: (reference, net, net, size, what it does).
# Owned: 2512 (RC2512JK-070RL), 2010 (RC2010JK-070RL), 1210 (AC1210JR-070RL).
JUMPERS = [
    ("JP2", "+5V_M", "+5V_L", "2512", "+5V over +3V3_SENS"),
    ("JP3", "NEUTRAL", "NEUTRAL_J", "2010", "NEUTRAL over APPLY, +5V_SAFE and +5V_F"),
    ("JP4", "+5V", "+5V_F", "2512", "+5V to F201 over NEUTRAL, APPLY and +5V_SAFE"),
    ("JP5", "CAN_RX", "CAN_RXU", "1210", "CAN_RX over +3V3"),
    ("JP6", "RESET_N", "RESET_J", "2010", "RESET_N to the ISP header over GND"),
    ("JP7", "ISP_MISO", "MISO_J", "1210", "ISP_MISO over ISP_SCK"),
    ("JP8", "GND", "GND_T", "2512", "GND from the board edge to the Teensy side, over +5V_L"),
    ("JP9", "ACT_WIPER", "ACT_WIPER_J", "2010", "ACT_WIPER over +5V_M and GND"),
    ("JP10", "GND", "GND_B", "2512", "GND to the CL86T buffer over DIR, ENA_N, ALARM_IN and INPOS_IN"),
    ("JP11", "ENA_N", "ENA_NJ", "2010", "ENA_N over DIR and GND_B"),
    ("JP12", "INPOS_IN", "INPOS_INJ", "2010", "INPOS_IN to its LED over ALARM_IN"),
    ("JP13", "+5V_I", "+5V_M", "2010", "+5V over HEARTBEAT and APPLY"),
    ("JP14", "+5V", "+5V_I", "2010", "+5V from To Outputs over APPLY, SAFE_OK and NEUTRAL"),
]
# The far side of a jumper on a net that has many pins: these pins are on the second net, every other pin on the
# first. make_sch.py renames them; check_nets.py joins the two again.
SPLIT = {
    "GND_T": """C16.2 C17.2 C402.2 C403.2 C5.2 C6.2 C8.2 C9.2 D202.1 D205.1 J16.3 J6.2 Q1.2 R11.2 R17.2 R204.2
                R6.2 R8.2 U1.1 U1.34 U1.47 U3.1 U4.2 U401.13""",
    "GND_B": "U401.1 U401.2 U401.4 U401.7 U401.10 C401.2",
    "+5V_M": "C203.1 C4.1 C9.1 R214.1 TP2.1 U201.1 U3.3", "+5V_I": "J243.2",
    "ENA_NJ": "J403.6", "INPOS_INJ": "D402.1",
}
SPLIT = {p: n for n, ps in SPLIT.items() for p in ps.split()}
