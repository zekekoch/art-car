# Drive controller M4 Steering interface, rev A

Module 4 of 5 for the Loha Dragon drive controller. It sits between the Teensy on M1 and the CL86T steering driver: step, direction and enable go out, alarm and in-position come back, and the steering angle pot is filtered on its way to the Teensy.

**Status:** schematic only, generated and checked with KiCad 10.0.8; no board layout, nothing built. ERC reports no electrical violations. The 76 warnings in `docs/erc-report.txt` are all "library not in the current configuration", from running KiCad off its disk image without a user profile.

## Files

| Path | What |
|---|---|
| `drive-steering-m4.kicad_pro` | Open this in KiCad. Carries the Othermill design rules. |
| `drive-steering-m4.kicad_sch` | Schematic |
| `docs/schematic.pdf` | Schematic, A4 |
| `docs/netlist.net` | Netlist |
| `tools/` | Scripts that generated the project |

## Circuit

- **Outputs:** three gates of a 74AHCT125 (U1), powered from 5 V, sink the driver's optocoupler inputs. The driver's PUL+, DIR+ and ENA+ all go to 5 V; the gate pulls the minus side low to turn the optocoupler on. The gates accept the Teensy's 3.3 V as a valid high.
- **Polarity:** a LOW from the Teensy turns the optocoupler on, so step and enable are active-low in firmware.
- **Idle state:** R1 to R3 pull the three inputs high. While the Teensy is in reset its pins float, the outputs stay off, no steps are sent, and the driver stays enabled and holds the wheels.
- **Alarm and in-position:** the driver's two outputs are isolated transistors that pull low. Each gets a 4.7 k pull-up to 3.3 V, a 1 k / 100 nF filter, and an LED that lights while the output is low.
- **Angle pot:** fed from the sensor 3.3 V supply, filtered by 1 k / 100 nF. R11 pulls a broken wiper wire to 0 V, so keep the pot's working range away from its 0 V end and treat a near-zero reading as a fault.
- **F1:** resettable fuse on the 5 V sent to the driver.

## Connectors

| Ref | To | Pins |
|---|---|---|
| J20 | M1 J12, wired 1:1 | +5V, GND, +3V3, +3V3_SENS, STEP, DIR, ENA, ALARM, INPOS, STEER_POT |
| J3 | CL86T | +5V_DRV, STEP_N, DIR_N, ENA_N, ALARM_IN, INPOS_IN, GND |
| J4 | Angle pot | +3V3_SENS, POT_WIPER, GND |

J3 at the driver: pin 1 to PUL+, DIR+ and ENA+ joined; pins 2 to 4 to PUL-, DIR-, ENA-; pin 5 to ALM+; pin 6 to PEND+; pin 7 to ALM- and PEND-. Set driver switch 8 on for the in-position output.

## Bench test

1. Power from M1 with the driver unplugged: all three outputs read 5 V through a 1 k test resistor to 5 V, both LEDs off.
2. Hold the Teensy in reset: outputs unchanged.
3. Connect the driver: the motor holds. Send steps: it turns. The green LED follows in-position.
4. Hold the shaft until the driver faults: red LED on, ALARM reads low at the Teensy.

## Not yet known

- **Which state the alarm output rests in.** This design assumes it pulls low on a fault. If so, a broken alarm wire reads as "no fault". Check whether the driver's tuning software can invert it so that a broken wire reads as a fault.
- **Whether in-position pulls low when in position or when moving.** The green LED will show it on the bench.

## Regenerating

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the schematic, then runs ERC and exports the PDF and netlist. It overwrites the schematic, so use it only until you start editing in KiCad.
