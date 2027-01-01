# How this board differs, pin for pin, from the three it replaces. Read by check_nets.py.
# GONE: parts here that kept an old number but do another job, so the old net says nothing about them.
GONE = set()
# MOVED: (old board, part, pin) -> (part, pin) here.
#   The TO-92 parts are SOT-23 here, and their pins are numbered differently.
#   Several Teensy signals are on other pins, so their tracks leave in the link's order; the firmware needs the same change.
def _swap(folder, ref, new, pins):
    return {(folder, ref, a): (new, b) for a, b in pins.items()}
_NPN = {"1": "2", "2": "1", "3": "3"}              # E B C -> B E C
MOVED = {}
MOVED.update(_swap("drive-core-m1", "Q1", "Q1", _NPN))
MOVED.update(_swap("drive-safety-m2-revA", "Q1", "Q201", _NPN))
MOVED.update(_swap("drive-safety-m2-revA", "Q2", "Q202", _NPN))
MOVED.update(_swap("drive-core-m1", "U3", "U3", {"1": "1", "2": "3", "3": "2"}))      # GND VIN VOUT -> GND VOUT VIN
# STEP uses the buffer's fourth gate here, not its first; DIR and ENA have swapped gates and pull-ups.
MOVED.update(_swap("drive-steering-m4", "U1", "U401", {"1": "13", "2": "12", "3": "11", "11": "3", "12": "2", "4": "10", "5": "9", "6": "8", "10": "4", "9": "5", "8": "6"}))
for _p in "12":
    MOVED[("drive-steering-m4", "R2", _p)] = ("R403", _p); MOVED[("drive-steering-m4", "R3", _p)] = ("R402", _p)
# To CL86T driver (J403) has one pin per driver terminal, in the driver's order, where M4's J3 had one for each net.
MOVED.update(_swap("drive-steering-m4", "J3", "J403", {"1": "1", "2": "2", "3": "4", "4": "6", "5": "9", "6": "7", "7": "10"}))
# JOINED: nets of one old board that are one net here on purpose.
JOINED = set()
# The Teensy: M1's pin number -> the pad here, by signal. HEARTBEAT now has R20 in series, so pad 39 is HB_T.
TEENSY = {"FWD": ("4", "23"), "REV": ("5", "28"), "FS1": ("6", "24"), "STEP": ("8", "4"), "DIR": ("9", "6"), "ENA": ("10", "5"),
          "INPOS": ("12", "11"), "ALARM": ("11", "13"), "BRAKE_PWM": ("13", "25"), "BRAKE_DIR": ("14", "26"), "BRAKE_FAULT": ("16", "27"),
          "STEER_POT": ("19", "41"), "LIGHTS_TX": ("21", "42"), "SAFE_OK_3V3": ("24", "38"), "NEUTRAL_3V3": ("25", "37"),
          "BRAKE_CS": ("36", "30"), "BRAKE_POT": ("37", "40")}
for _s, (_a, _b) in TEENSY.items():
    MOVED[("drive-core-m1", "U1", _a)] = ("U1", _b)
# M1's Teensy pins whose job is gone or done another way: the Sevcon CAN pair, I2C, the two supply readings
# (one now, SUPPLY_SENSE, divided on the Outputs board) and HEARTBEAT (through R20).
SKIP = {("drive-core-m1", "U1", p) for p in ("20", "22", "23", "39", "40", "41", "42")} | {("drive-core-m1", "C6", "1"),
                                                                                                 ("drive-steering-m4", "U1", "13")}      # the unused gate's enable: +5V there, GND here
