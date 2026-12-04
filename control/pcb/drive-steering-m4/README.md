# Drive controller M4 Steering interface, rev A

Module 4 of 5 for the Loha Dragon drive controller. It sits between the Teensy on M1 Core and the CL86T steering driver: step, direction and enable go out, alarm and in-position come back, and the steering angle pot is filtered on its way to the Teensy.

**Status:** milled and populated, reported 4 December 2026; not yet tested. Laid out 3 December 2026: ERC 0 violations, DRC 0 violations, 0 unconnected, 0 schematic parity issues (KiCad 10.0.8). Bench sketch: `docs/m4_bench_test/m4_bench_test.ino`.

M4 and M5 Brake stay separate boards (decision of 3 December 2026 in `project.html`).

## Files

| Path | What |
|---|---|
| `drive-steering-m4.kicad_pro` | Open this in KiCad. Carries the Othermill design rules. |
| `drive-steering-m4.kicad_sch` | Schematic |
| `drive-steering-m4.kicad_pcb` | Board, placed and routed by `tools/make_pcb.py` |
| `m4_steering.pretty` | Milled-board footprints: SL headers, LED, polyfuse (from `tools/make_fp.py`) |
| `fab/drive-steering-m4-B_Cu.gbr`, `fab/drive-steering-m4-Edge_Cuts.gbr` | Copper and outline Gerbers for the mill |
| `fab/drive-steering-m4.xln`, `fab/drive-steering-m4.txt` | Drill file (Excellon, mm), the same data under the two names Bantam lists |
| `docs/board.svg` | Both sides, copper and wire links |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Placement sheets for soldering each side, with the wire links listed |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Print at 100 % to lay parts on; the bottom one is mirrored, as the copper is seen |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Each side with every track, part and connector pin named, for probing. Names and colours from `tools/bottom_labels.json` |
| `docs/schematic.pdf`, `docs/circuit.svg` | Schematic, and the circuit redrawn for reading |
| `docs/netlist.net`, `docs/bom.csv` | Netlist and parts list |
| `docs/erc-report.txt`, `docs/drc-report.txt`, `docs/net-check.txt` | Check results |
| `tools/` | The scripts that generate all of the above |

## Circuit

- **Outputs:** three gates of a 74AHCT125 (U1), powered from 5 V, sink the driver's optocoupler inputs. The driver's PUL+, DIR+ and ENA+ all go to 5 V; the gate pulls the minus side low to turn the optocoupler on. The gates accept the Teensy's 3.3 V as a valid high.
- **Polarity:** a LOW from the Teensy turns the optocoupler on, so step and enable are active-low in firmware.
- **Idle state:** R1 to R3 pull the three inputs high. While the Teensy is in reset its pins float, the outputs stay off, no steps are sent, and the driver stays enabled and holds the wheels.
- **Alarm and in-position:** the driver's two outputs are isolated transistors that pull low. Each gets a 4.7 k pull-up to 3.3 V, a 1 k / 0.1 µF filter, and an LED that lights while the output is low: the alarm LED (D1, red) and the in-position LED (D2, green).
- **Angle pot:** fed from the sensor 3.3 V supply, filtered by 1 k / 0.1 µF. R11 pulls a broken wiper wire to 0 V, so keep the pot's working range away from its 0 V end and treat a near-zero reading as a fault.
- **F1:** Bourns MF-R050 resettable fuse (500 mA hold) on the 5 V sent to the driver. The schematic named the MF-RG500 footprint until 3 December 2026; that is a 5 A part, the same mistake M1 had.

## Connectors

All three are Molex SL vertical headers, 2.54 mm pitch, signals only. Pin 1 is the square pad.

**From Core (J20)** is two 5-pin headers in line (2 x 70543-0004), the same split as Core's Steering connector (J12): an SL header body runs 2.5 mm past its end pins, so the second half starts 5.3 mm after the first half's last pin. The pin numbers run straight through both halves, and the pin order is J12's, so one cable with a pair of 5-pin housings at each end runs 1:1. `tools/check_nets.py` reads `../drive-core-m1/docs/netlist.net` and fails if any J20 pin differs from J12's.

| Connector | Part | Pins, 1 first |
|---|---|---|
| From Core (J20) | 2 x Molex 70543-0004 | STEP, DIR, ENA, ALARM, INPOS, +5V, GND, +3V3, STEER_POT, +3V3_SENS |
| To CL86T (J3) | Molex 70543-0006 | +5V_DRV, STEP_N, DIR_N, ENA_N, ALARM_IN, INPOS_IN, GND |
| To angle pot (J4) | Molex 70543-0002 | +3V3_SENS, POT_WIPER, GND |

Core's J12 pin 8 is its net `+3V3_B`, the Teensy's second 3V3 pin; here it is `+3V3`.

To CL86T (J3) at the driver: pin 1 to PUL+, DIR+ and ENA+ joined; pins 2 to 4 to PUL-, DIR-, ENA-; pin 5 to ALM+; pin 6 to PEND+; pin 7 to ALM- and PEND-. Set driver switch 8 on for the in-position output.

### Driver settings

Read off the driver on the car (Zeke's photo, 3 December 2026). On the car today only PUL+, PUL-, DIR+ and DIR- are wired; ENA, BRK/PEND and ALM are empty, and the encoder block (EB+, EB-, EA+, EA-, VCC, EGND) is fully wired, so the motor has an encoder.

| Setting | Position | Why |
|---|---|---|
| Control signal level (5V / 24V selector on the label) | 5V | M4 drives PUL+, DIR+ and ENA+ from +5V_DRV |
| SW6, control mode | Close | Closed loop; the alarm and in-position outputs depend on the encoder |
| SW8, BRK/PEND | on (Pend) | The BRK/PEND terminals become the in-position output |

ALM and BRK/PEND each have their own minus terminal (ALM-, BRK/PEND-); both go to To CL86T (J3) pin 7.

## Board

70 x 58 mm, single-sided FR-1, copper on the bottom, M3 holes in the corners. Through-hole parts (the three connectors, F1, D1, D2) go in from the plain side; the 1206 parts and U1 (SOIC-14) sit on the copper side. Drills: 0.9 mm (LEDs, polyfuse, wire links), 1.1 mm (SL headers), 3.2 mm (mounting holes).

From Core (J20) runs down the left edge. To CL86T (J3) and To angle pot (J4) run down the right edge, J4 with pin 1 at the bottom so the pot's 3.3 V and wiper tracks do not cross. The alarm LED (D1) and in-position LED (D2) sit beside To CL86T (J3), on its inboard side, so they show from the right-hand end of the board. Coordinates below are mm from the board's top-left corner, seen from the plain side.

- **Rules:** 0.4 mm clearance and 0.4 mm minimum track, so a 1/64" end mill fits every gap. Signal tracks are 0.4 mm; +5V and GND are 0.8 mm where they have room and 0.4 mm where they pass between pads. Rule floor is Bantam's 0.254 mm for the Othermill (`tools/set_rules.py`).
- **Corners are rounded,** 1.5 mm radius where there is room and down to 0.3 mm where the legs are short; a corner stays sharp if no arc fits.
- **Each net is one tree.** `tools/make_pcb.py` fails the build if any net's copper closes a loop.
- **U1's ground is a spine** down the middle of the chip, between its two pin rows, joining pins 1, 4, 7, 10 and 12; it leaves through the top end of the chip to C1.
- **Parts used as bridges:** STEP runs between F1's two pads, and GND runs up between R8's pads to C2.
- **Why there are links at all:** J20 has the three supplies (pins 6 to 8) below the five signals, and U1, R1 to R3 and F1 sit above those signals, so +5V, +3V3 and GND each cross them once. The 74AHCT125 has each gate's input and output side by side, so one of the three inputs has to cross another signal; DIR does, by running round the top edge of the board and dropping in on a link.

### Wire links

Five, drawn on F.Cu in KiCad and red in `docs/board.svg`, numbered L1 to L5 on `docs/populate-top.svg`. Each is a straight preformed breadboard jumper (24 AWG, the AUSTOR kit) on the plain side, soldered into two 0.9 mm holes with 2 mm pads. Hole spacing is a whole number of 0.1 in pitches, within 0.1 mm.

| Link | Net | From | To | Jumper | What it carries |
|---|---|---|---|---|---|
| L1 | DIR | 60.2, 8.2 | 51.2, 17.2 | 5 pitches (12.7 mm), the 12 mm jumper | DIR from the top edge, over +5V_DRV and STEP_N, to U1 pin 5 |
| L2 | +5V | 20.2, 12.4 | 11.2, 24.8 | 6 pitches (15.2 mm), the 15 mm jumper | +5V from From Core (J20 pin 6) to U1, C1 and F1 |
| L3 | +3V3 | 24.2, 13.6 | 11.8, 32.8 | 9 pitches (22.9 mm), the 22 mm jumper | +3V3 from From Core (J20 pin 8) to the pull-ups R1 to R3 |
| L4 | GND | 36.0, 13.6 | 19.6, 25.6 | 8 pitches (20.3 mm), the 20 mm jumper | Ground from beside C3 to U1's ground spine and C1 |
| L5 | +3V3 | 42.0, 33.4 | 35.6, 37.6 | 3 pitches (7.6 mm), the 7 mm jumper | +3V3 over INPOS_IN to R4, R6, R7 and R9 |

**Link pad clearances.** Every link pad is at least 0.8 mm from any other net's track or pad and at least 1 mm from any surface-mount pad, copper edge to copper edge. M1's SDA bridge (3 December 2026) showed that the 0.4 mm the end mill needs is too little beside a pad with a wire soldered into it. `tools/make_pcb.py` measures every link pad at its real size and fails the build below either figure; the router keeps a wider margin so the check passes. On this board the closest are 1.30 mm to another net's track (L5's lower pad, to GND) and 1.29 mm to a surface-mount pad (L4's upper pad, to U1 pin 1). No two links share a hole.

`LINK_PITCHES`, `LINK_TRACK_GAP` and `LINK_SMD_GAP` near the top of `tools/make_pcb.py` set the jumper lengths and the two clearances.

### How the layout is made

`tools/make_pcb.py` places the parts from `tools/placement.py` and routes the nets in the order and through the points given in `tools/route_order.txt`, then adds wire links where copper cannot get through. The router is M1's (`tools/router.c`). It passes DRC, but nobody has looked at it for noise, and a hand pass in KiCad might remove a link.

## Before milling

- **Print `docs/assembly-bottom.pdf` at 100 % and lay the parts on it.** The SL header footprints are the enlarged-pad ones made the same way as M1's and M3's. The 5 + 5 split is M1's and the 3-pin header is the size M2 uses, both on built boards; the 7-pin single header has not been on a built board. The polyfuse pads assume the MF-R050's 5.1 mm lead spacing on a 5.0 mm footprint, as on M1. None of these have been checked against the physical parts for this board.
- **Check orientation in Bantam.** This is a bottom-copper job; compare the preview with `docs/assembly-bottom.pdf`.
- **Measure the blank** and enter its thickness in Bantam (`docs/bench.md`).

## Parts on hand

Checked against `control/orders/digikey-parts-owned.md` on 3 December 2026.

- In the list: SN74AHCT125DR (10), Molex 70543-0004 5-pin SL (28), 70543-0006 7-pin SL (3, ordered 23 November 2026), Bourns MF-R050 (10), Kingbright WP710A10ID red and WP710A10GD green LEDs, 1206 resistors 10 k, 4.7 k, 1 k and 1 M, 1206 0.1 µF capacitors.
- **Not in the list:** the Molex 70543-0002 3-pin SL header for To angle pot (J4). `docs/bench.md` says 3-pin SL headers are owned in quantity; they would be from an order not in the DigiKey list.

## Bench test

`docs/m4_bench_test/m4_bench_test.ino` runs on M1's Teensy with M1's Steering connector (J12) plugged into From Core (J20) and M1 powered from its Power in (J1); USB alone leaves +5V off. Open the Serial Monitor and type `?`. It sets STEP, DIR and ENA to static levels for the meter checks (`1`, `2`, `3`), sends single slow pulses (`p`), makes ramped moves that never pass a soft limit (one gearbox output turn each side of zero by default), and prints every change of ALARM and INPOS as it happens, stopping the steps if ALARM changes.

0. Before connecting: check the driver's 5V / 24V selector is on 5V, SW6 on Close and SW8 on (see Driver settings).
1. Power from M1 with the driver unplugged: all three outputs read 5 V through a 1 k test resistor to 5 V, both LEDs off.
2. Hold the Teensy in reset: outputs unchanged. A Teensy 4 has no reset button; pressing its program button puts it in the bootloader, which leaves the pins floating the same way.
3. Connect the driver: the motor holds. Send steps: it turns. The in-position LED (D2) follows in-position.
4. **Alarm polarity.** With the driver powered and holding, note the alarm LED (D1) and read ALARM at the Teensy. Then hold the shaft or pull a motor phase until the driver faults (its own red LED blinks a code; 7 blinks is a following error) and read both again. Record which state is healthy in the Test log, then set the firmware polarity and D1's colour to match (below).

## Not yet known

- **Which state the alarm output rests in.** Two sources disagree. This design was drawn assuming the output conducts (ALARM low) only on a fault. Byron's handover notes (`base vehicle/byron-handover/Programming Architecture/Development_Priorities.md`, P0-A) say it conducts in normal running and goes open on a fault, so ALARM reads high on a fault; that is the fail-safe way round, because a broken alarm wire then also reads as a fault. The board works either way; only the firmware polarity and the meaning of D1 change. D1 lights while ALARM is low: if Byron is right it lights while the driver is healthy, so fit a green LED there instead of red. D1 is a 3 mm LED, so the swap needs no layout change. Bench test step 4 settles it.
- **Whether in-position pulls low when in position or when moving.** The in-position LED (D2) will show it on the bench.

## Test log

Newest first. A result reported without a reading is recorded as "passed, as reported".

Nothing yet: milled and populated (reported 4 December 2026), not yet tested.

## Errata

None found yet.

## Next rev

- **Try an octal buffer with inputs on one side and outputs on the other** in place of U1, such as the SN74AHCT245DW already on hand (`control/orders/digikey-parts-owned.md`). STEP, DIR and ENA could then run straight through, which would remove the DIR link (L1). Check its output current against the CL86T's optocoupler inputs first.

## Regenerating

`tools/build.sh` rewrites the footprints, schematic, board and every file under `docs/` and `fab/`, and runs ERC, the net checks, DRC with schematic parity, the link-pad clearance check and the one-tree check. It overwrites the schematic and the board, so use it only until they have been edited in KiCad, and check first that KiCad does not have the project open (`pgrep -lf eeschema`, `pgrep -lf pcbnew`). `tools/build.sh --sch` stops after the schematic.
