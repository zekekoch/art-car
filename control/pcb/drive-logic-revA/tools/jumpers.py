# 0 ohm jumpers on the copper side, in place of wire links. Each one joins two halves of a net and carries it over
# the tracks that pass between its pads: (reference, net, net, size, what it does).
# Owned: 2512 (RC2512JK-070RL), 2010 (RC2010JK-070RL), 1210 (AC1210JR-070RL).
JUMPERS = [
    ("JP2", "+5V", "+5V_L", "2512", "+5V over GND and +3V3_SENS"),
    ("JP3", "NEUTRAL", "NEUTRAL_J", "2512", "NEUTRAL over APPLY and +5V_SAFE"),
    ("JP4", "+5V", "+5V_F", "2512", "+5V to F201 over NEUTRAL, APPLY and +5V_SAFE"),
    ("JP5", "CAN_RX", "CAN_RXU", "1210", "CAN_RX over +3V3"),
    ("JP6", "RESET_N", "RESET_J", "2010", "RESET_N to the ISP header over +5V and GND"),
    ("JP7", "ISP_MISO", "MISO_J", "1210", "ISP_MISO over ISP_SCK"),
    ("JP9", "ACT_WIPER", "ACT_WIPER_J", "2010", "ACT_WIPER over +5V and GND"),
]
