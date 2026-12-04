# Drive controller M5: Brake drive

Rev A schematic, 11 November 2026. Not laid out, not built, not bench-tested.

Module 5 of 5 in `control/pcb/drive-board-wiring.md`. It drives the PA-14P brake actuator from a Pololu G2 24v13 H-bridge and lets the safety module (M2) take the H-bridge away from the Teensy in hardware.

- Schematic: `drive-brake-m5.kicad_sch`, PDF in `docs/schematic.pdf`
- Netlist: `docs/netlist.net` (26 nets)
- Rules check: `docs/erc-report.txt` — 0 errors; all 80 warnings are "library not in the current configuration", because KiCad ran from the disk image with no user profile

## Who drives the H-bridge

A 74HCT157 mux (U1) sits between the Teensy and the Pololu driver.

| APPLY | NEUTRAL | Driver PWM | Driver DIR | Result |
|---|---|---|---|---|
| low | low | Teensy | Teensy | Normal closed-loop braking |
| high | low | held on | low | Extend at the current limit (brake on) |
| any | high | held on | high | Retract to the actuator's internal limit switch (brake off) |

- APPLY and NEUTRAL arrive from M2 on J31 as 5 V signals. Each has a 10 k pull-down, so with J31 unwired the Teensy always has control. That is how M5 gets tested before M2 exists.
- A yellow LED lights while either override is active.
- BRAKE_PWM and BRAKE_DIR have 10 k pull-downs, so a resetting Teensy commands no drive. The Pololu driver brakes the motor (both outputs low) whenever PWM is low.
- The mux runs from 5 V and reads the Teensy's 3.3 V as a valid high. The Pololu inputs accept up to 5.5 V.

## Actuator polarity is fixed by the hardware override

DIR high makes OUTA, and so J2 pin 1, positive. NEUTRAL drives DIR high, so **J2 pin 1 positive must retract the actuator (brake off)**. If the first bench test extends it instead, swap the two motor wires at J2. Firmware then follows the same convention: DIR low applies.

## Current limit (R7)

A resistor from VREF to ground lowers the driver's limit from its 30 A default. Pololu gives one point: 100 k is about 16 A, and says the threshold is imprecise at low settings.

R7 is drawn as 22 k, which I estimate at about 5 A by extrapolating from those two points. Treat it as a placeholder:

1. Measure the PA-14P stall current at 24 V and at 12 V (open item in the wiring doc).
2. Pick a limit above normal running current and below what the linkage tolerates.
3. Fit R7, then measure VREF with a meter. Limit in amps = (VREF − 0.05 V) / 0.04.

The same limit applies in all three modes, including the hardware apply.

## Fault and current sense

- **Fault:** the driver's FLT output is open-drain. R8 pulls it up to +3V3_SENS, so BRAKE_FAULT is low on a fault. A red LED lights at the same time. Faults are not latched in the driver.
- **Current sense:** 40 mV/A plus about 50 mV offset, so 5 A reads 0.25 V. The reading is zero while PWM is low and while the driver is current-limiting, so firmware must sample during the on-time. Pololu says not to put a capacitor directly on CS; R10 (10 k) sits between the pin and the 100 n filter cap.
- **Position pot:** same input as the steering pot on M4. R12 pulls a broken wiper wire to 0 V.

## Connectors

| Ref | Poles | Wago parts | Nets |
|---|---|---|---|
| J30 | 9 | 2601-1105 + 2601-1104 | VM, GND, +5V, +3V3_SENS, BRAKE_PWM, BRAKE_DIR, BRAKE_FAULT, BRAKE_CS, BRAKE_POT (M1's rev A board splits this: VM and GND on J15, the rest on J13 in M1's own pin order; see M1's README) |
| J31 | 3 | 2601-1103 | APPLY, NEUTRAL, GND (from M2) |
| J2 | 5 | 2601-1102 + 2601-1103 | BRAKE_M+, BRAKE_M-, +3V3_SENS, POT_WIPER, GND |

Use 16 AWG for VM, GND and the two motor wires.

## Stand-in until the Pololu driver arrives

Planned 4 December 2026, not yet wired: a Cytron MDD20A (channel 1) driven straight from M1, with no M5 board. Byron's car used the MDD10A, which has the same inputs. The MDD20A reads 1.5 V and up as high, so the Teensy's 3.3 V drives it directly; it runs from 6 to 30 V and needs no logic supply. PWM low brakes the motor (both outputs low), as the Pololu does.

| MDD20A | From M1 |
|---|---|
| PWM1 | BRAKE_PWM, M1's Brake connector (J13 pin 4), Teensy pin 11 |
| DIR1 | BRAKE_DIR, M1's Brake connector (J13 pin 5), Teensy pin 12 |
| GND (signal) | any M1 GND pin; the Brake connector (J13) has none |
| VB+ / VB− | VM and GND on M1's Brake power connector (J15), 16 AWG. Check polarity first: Cytron says reversed power destroys the board |
| M1A / M1B | actuator motor. Opposite to the Pololu: MDD DIR high makes M1B positive. Put the wire meant for M5's J2 pin 1 on M1B, so DIR high still retracts and firmware written now carries over |

The pot goes to M1's Brake connector as it would through M5: +3V3_SENS (J13 pin 7), wiper to BRAKE_POT (J13 pin 3), and its ground to an M1 GND pin.

Fit a 10 k pull-down from PWM1 to GND at the MDD20A header: the datasheet says nothing about pull-downs, and the Teensy's pins float while it boots. Set the PWM to 20 kHz or below (`analogWriteFrequency(11, 20000)`).

What the stand-in lacks against M5: no hardware APPLY or NEUTRAL from M2 (the Teensy alone controls the brake), no current limit below the MDD20A's own (60 A peak), and no fault or current-sense signal (BRAKE_FAULT and BRAKE_CS read nothing).

## Bench test

1. **Power only.** Connect J30 to M1 with no actuator. Both LEDs off. Measure VREF and compute the limit.
2. **Polarity.** Connect the actuator. Jumper J31 pin 2 (NEUTRAL) to +5V. Yellow LED on; the actuator must retract and stop at its limit switch. Swap the motor wires if it extends.
3. **Hardware apply.** Move the jumper to J31 pin 1 (APPLY). The actuator extends. Stall it by hand or against the linkage and confirm with a clamp meter that current holds near the limit. Remove the jumper within a few seconds; M2 will time this in the real system.
4. **Teensy control.** With J31 open, run a sketch that ramps PWM in each direction. Check that BRAKE_POT tracks position and BRAKE_CS reads about 40 mV/A.
5. **Open wiper.** Pull the wiper wire from J2 pin 4. BRAKE_POT must read near 0.

## Unverified

- **Pololu header order.** The G2 symbol's pads are named (PWM, DIR, FLT …), not numbered. I could not confirm the physical order of the eight-pin logic header from the product page; read it off the board before layout.
- **R7 value**, as above.
- **Full retraction in neutral.** Whether running the actuator to its internal retract limit is safe for the brake linkage. If it is not, M2 must time the NEUTRAL signal the way it times APPLY.
- **12 V operation.** On the house battery alone VM is about 11.5 V. The driver works down to 6.5 V, but actuator force and speed at 12 V are unmeasured.
- **SLP** is left unconnected; the board pulls it high, so the driver is always awake.

## Regenerating

`tools/build.sh` rewrites the schematic from `tools/make_sch.py` and `tools/make_lib.py`, then runs the rules check and exports the PDF and netlist. It overwrites any edits made in KiCad.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```
