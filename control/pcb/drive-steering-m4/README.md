# Drive controller M4 Steering interface, rev A

Module 4 of 5 for the Loha Dragon drive controller. It sits between the Teensy on M1 Core and the CL86T steering driver: step, direction and enable go out, alarm and in-position come back, and the steering angle pot is filtered on its way to the Teensy.

**Status:** bench-tested alone, 31 December 2026: steps 1 to 4 passed after U1 was replaced (Test log). Next is step 5, at the driver. Populated 4 December 2026. Milled 4 December 2026; one bridge beside R10 cut by hand (Errata). Laid out 3 December 2026: ERC 0 violations, DRC 0 violations, 0 unconnected, 0 schematic parity issues (KiCad 10.0.8). Bench sketch: `docs/m4_bench_test/m4_bench_test.ino`.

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
| `docs/connector-labels.pdf` | Stick-on pin and name labels for the three headers, one strip of 1/2 in DYMO tape (`scripts/make_connector_labels.py --board m4`). From Core (J20) gets one piece for each 5-pin half |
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

**Check which leg of the pot is the wiper before wiring it.** On the blue 10 k pot used on the bench the wiper is the rear leg, marked 2, not the middle one (31 December 2026). With the middle leg on POT_WIPER, turning the knob to one end shorted +3V3_SENS to GND. At the plug, +3V3_SENS to GND must stay at the pot's full resistance over the whole turn.

Core's J12 pin 8 is its net `+3V3_B`, the Teensy's second 3V3 pin; here it is `+3V3`.

To CL86T (J3) at the driver: pin 1 to PUL+, DIR+ and ENA+ joined; pins 2 to 4 to PUL-, DIR-, ENA-; pin 5 to ALM+; pin 6 to PEND+; pin 7 to ALM- and PEND-. Set driver switch 8 on for the in-position output.

### Driver settings

Read and tested at the car, 1 January 2027 (Zeke). The switches were already set this way and ON is down; what each one does is from the driver's label. All ten signal terminals are now wired to M4; the branches are short jumpers at the driver.

| Setting | Position | Why |
|---|---|---|
| Control signal level (5V / 24V selector on the label) | 5V | M4 drives PUL+, DIR+ and ENA+ from +5V_DRV |
| SW1 to SW4, pulses per turn | on, off, on, on | 1600 steps per motor turn, 48,000 per gearbox output turn |
| SW5, DIR | off (CW) | Positive steps turn the output shaft clockwise, looking at the shaft |
| SW6, control mode | off (Close) | Closed loop; the alarm and in-position outputs depend on the encoder |
| SW7, pulse mode | off (Pul/Dir) | Step and direction |
| SW8, BRK/PEND | on (Pend) | The BRK/PEND terminals become the in-position output |
| S1, current | 4 (7.0 A peak, 5.0 A RMS) | The motor is rated 6.0 A |

| Signal at the Teensy | 1 | 0 |
|---|---|---|
| ALARM | no fault, **or the driver is off or the alarm wire is broken** | fault; the alarm LED (D1) is on |
| INPOS | moving, in fault, or nothing connected | in position; the in-position LED (D2) is on |

**Firmware:** ALARM=1 alone does not prove the driver is there. Also require INPOS=0 once a move has ended. INPOS flickers for about 1 ms as it settles, so debounce both. The ALARM sense is the opposite of the CL86T V3.0 manual and of Byron's notes, which say the output conducts when healthy.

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
- **Not in the list, but on hand:** the Molex 70543-0002 3-pin SL header for To angle pot (J4). Zeke has several (4 December 2026); they are from an order not in the DigiKey list.

## Bench test

Steps 1 to 4 need neither the driver nor the motor. Steps 5 to 7 are at the car.

1. **Unpowered, with a meter.** No short between +5V, +3V3, +3V3_SENS and GND (From Core, J20 pins 6, 8, 10 and 7). +3V3_SENS (J20 pin 10) is open to both POT_WIPER (To angle pot, J4 pin 2) and STEER_POT (J20 pin 9): this checks the cut beside R10 (Errata). Each wire link, L1 to L5, reads continuous end to end.

Steps 2 to 4 use M1's bench sketch (`../drive-core-m1/docs/m1_bench_test`), so nothing needs flashing. It drives STEP, DIR and ENA (keys `s`, `d`, `e`; `0` for all low) and prints ALARM, INPOS and STEER_POT twice a second. Only M4 is plugged into M1. M1's U4 (CAN) is not needed.

2. **Power from M1 with the driver unplugged.** +5V_DRV (To CL86T, J3 pin 1) reads 5 V, which proves F1. +3V3_SENS (To angle pot, J4 pin 1) reads 3.3 V. Both LEDs are off. The report shows ALARM=1 and INPOS=1: the sketch has the Teensy's pull-downs on, so 1 can only come from M4's pull-ups, and 0 on both means M4 is unplugged or the cable halves are swapped.
   - Outputs: after `0`, STEP_N, DIR_N and ENA_N (J3 pins 2 to 4) read near 0 V. `s`, `d` and `e` each raise their own pin to about 5 V; U1 drives both ways, so no pull-up resistor is needed.
   - Load: after `0`, 1 k from +5V_DRV (J3 pin 1) to each of J3 pins 2 to 4 leaves that pin under 0.5 V.
   - **Do not ground STEP, DIR or ENA (J20 pins 1 to 3) while a sketch is running.** Both bench sketches drive those pins, so that shorts a Teensy output.
3. **Hold the Teensy in reset.** After `0`, unplug USB and press the Teensy's button briefly (about 15 s wipes the sketch). STEP_N, DIR_N and ENA_N (J3 pins 2 to 4) all go to about 5 V, held there by R1 to R3. Cycle the power to restart the sketch.
4. **Stand in for the driver and the pot.** Never jumper +5V_DRV (J3 pin 1) to ALARM_IN or INPOS_IN (J3 pins 5 and 6): it puts 5 V toward the Teensy.
   - Alarm: short ALARM_IN (J3 pin 5) to GND (J3 pin 7). The alarm LED (D1) lights and the report shows ALARM=0.
   - In-position: short INPOS_IN (J3 pin 6) to GND (J3 pin 7). The in-position LED (D2) lights and the report shows INPOS=0.
   - Angle pot: put any pot from 1 k to 100 k on To angle pot (J4). STEER_POT follows the wiper from 0 to 3.3 V, and reads near 0 V with the pot unplugged.
   - Optional, with a scope: load the M4 sketch and look for clean pulses on STEP_N (J3 pin 2).
5. Before connecting the driver: check its 5V / 24V selector is on 5V, SW6 on Close and SW8 on (see Driver settings).
6. Load `m4_bench_test.ino` before the driver is connected: M1's bench sketch holds STEP, DIR and ENA on at startup. Connect the driver: the motor holds. Send steps: it turns. The in-position LED (D2) follows in-position.
7. **Alarm polarity.** With the driver powered and holding, note the alarm LED (D1) and read ALARM at the Teensy. Then hold the shaft or pull a motor phase until the driver faults (its own red LED blinks a code; 7 blinks is a following error) and read both again. Result: ALARM=1 is healthy (Driver settings).

`docs/m4_bench_test/m4_bench_test.ino` runs on M1's Teensy with M1's Steering connector (J12) plugged into From Core (J20) and M1 powered from its Power in (J1); USB alone leaves +5V off. Open the Serial Monitor and type `?`. It sets STEP, DIR and ENA to static levels for the meter checks of steps 2 and 3 (`1`, `2`, `3`), sends single slow pulses (`p`), makes ramped moves that never pass a soft limit (one gearbox output turn each side of zero by default), and prints every change of ALARM and INPOS as it happens, stopping the steps if ALARM changes. It is for steps 6 and 7; steps 2 to 4 use M1's bench sketch. Written 4 December 2026; built, loaded and run on the Teensy 4.1 on 1 January 2027.

## Test log

Newest first. A result reported without a reading is recorded as "passed, as reported".

| Date | Test | Result |
|---|---|---|
| 1 January 2027 | Bench test steps 5 to 7, with the CL86T and the steering motor on the car's 48 V | **Passed** (Zeke). +5V 4.947 V with everything on. 1,600 steps turned the output about 12° and 4,800 about 36°, clockwise for positive; `m4800` then `g0` brought a fresh mark back into line. ENA on: the motor ignores steps; off: it runs again. Healthy and at rest: driver green, ALARM=1, INPOS=0; INPOS=1 while moving. With the motor's A+ wire out (fitted and removed with the battery off): driver red, 4 blinks, ALARM=0, INPOS=1, alarm LED (D1) on. A+ back: no alarm, moves normally. The first report of the day, cable plugged in, also read ALARM=0 INPOS=1; the driver's lights were not noted, and it has not come back. |
| 31 December 2026 | Bench test steps 2 to 4, with the new U1, M1 on 24 V and only M4 plugged in | **Passed** (Zeke). SENSE_24V 23.9 V, SENSE_12V 0.1 V, ALARM=1, INPOS=1. +5V_DRV 4.946 V, +3V3_SENS 3.298 V, both LEDs off. STEP_N, DIR_N, ENA_N 0 V low and 4.947 V high; about 0 V low with 1 k to +5V_DRV. ALARM_IN to GND: ALARM=0; INPOS_IN to GND: INPOS=0; each lights its LED, but the colours are swapped (Errata). STEER_POT 0 to 3.3 V, smooth, on a 10 k pot, and 0 with it unplugged. Teensy in reset: all three outputs about 5 V. |
| 31 December 2026 | Checks on the replaced U1, unpowered | Every leg continuous to its connector pin, as reported. To GND with M4 unplugged: +5V_DRV OL, STEP_N 9 MΩ, DIR_N 4.8 MΩ, ENA_N 400 kΩ. +5V_DRV to GND 643 Ω with M4 on M1. Three U1 pads lifted during the swap and were repaired with wire (which three was not said). |
| 31 December 2026 | Pre-power checks before step 2, M4 unplugged from M1 | **U1 (74AHCT125) found blown.** At To CL86T (J3): STEP_N (pin 2) to GND 1.4 Ω, +5V_DRV (pin 1) to GND 66.4 Ω, STEP_N to +5V_DRV 67.3 Ω. With only U1 pin 3 lifted, the leg still read 1.4 Ω to GND and the track read OL, so the short is inside the chip. +5V_DRV to GND stayed 66.5 Ω. M1 alone read 1.58 kΩ from +5V to GND. U1 was the right way round. Cause not known. U1 replaced the same day (Zeke). |
| 4 December 2026 | Bench test step 1, unpowered: no short between the supplies and GND, the cut beside R10 open, wire links L1 to L5 continuous | Passed, as reported (Zeke). Board populated the same day. Steps 2 to 7 not yet done. |

## Errata

- **D1 and D2 are fitted in each other's place (31 December 2026).** On the built board the alarm LED (D1) is green and the in-position LED (D2) is red; the drawings say the reverse. The alarm LED lights only on a fault (step 7, 1 January 2027), so the drawings are right: swap the two LEDs. Until then, green means fault and red means in position.
- **Three U1 pads are repaired with wire (31 December 2026).** They lifted when U1 was replaced. Take care reworking U1 again.
- **Hairline bridge beside R10, cut by hand (Zeke, 4 December 2026).** The mill left a sliver of copper between an R10 pad and the +3V3_SENS track that passes it. Zeke cut it with a knife. Bantam's preview shows it before cutting: a small wing on the pad and a bump on the track, pointing at each other. The gap there runs from 0.93 mm at R10's POT_WIPER pad to 1.02 mm at its STEER_POT pad, so it crosses 1.00 mm, twice Bantam's 0.50 mm trace clearance, and the end mill cuts a little narrower than Bantam assumes (`docs/bench.md`). That this is the cause is a guess from this one bridge: M1, M2 and M3 rev B have 33 to 75 gaps of this width each and no other is known to have bridged.
- **Looking for the cause.** A first guess was the width of the gap, about twice Bantam's 0.50 mm trace clearance; the board has 32 gaps between two nets of 0.90 to 1.20 mm, far too many for that to be it.

  Zeke looked at the five pad-to-track gaps of 0.95 to 1.05 mm other than R10's on 4 December 2026 (U1 pin 8 to ENA, J20 pin 6 to GND, F1 pin 2 to STEP, J20 pin 1 to DIR, U1 pin 4 to DIR): all clean, as reported. At U1 pin 4 he could see the mill had used the 1/64" end mill. His guess is that at R10 Bantam used the 1/32" end mill instead. The board file fits that: four of the five clean places have a gap too narrow for the 1/32" end mill (under 0.794 mm) within 0.7 mm of them, so the 1/64" end mill cuts there anyway; R10 has none within 13 mm. F1 pin 2 is the exception, 6.2 mm from the nearest such gap and clean. Confirmed in Bantam's preview the same day: with "Use detail tool everywhere" ticked, the wing and bump beside R10 are gone. The cause is the 1/32" end mill, not the 1.00 mm gap as first guessed above.

- **From Core (J20) runs the opposite way to Core's Steering connector (J12) (Zeke, 4 December 2026).** J20 runs down M4's left edge with pin 1 at the top; J12 runs along M1's bottom edge with pin 1 at the left. Laid side by side with the connectors facing, the pin 1 ends land at opposite ends, so the 1:1 cable's two 5-pin halves cross and each ribbon flips over. Electrically it is right as long as each half is 1:1 and STEP to INPOS goes to STEP to INPOS: SL housings are keyed, so a half cannot go in backwards, but the two halves are both 5-pin and fit either header. Swapping them puts +5V, GND and +3V3 on the Teensy's STEP to INPOS pins. Before power, beep M1's J12 to M4's J20 pin 1 to pin 1 (STEP), pin 6 to pin 6 (+5V) and pin 7 to pin 7 (GND). Label the cable halves.

## Next rev

- **One wire per driver terminal.** To CL86T (J3) has 7 pins for the driver's 10 terminals, so its cable branches twice, and "making branched cables isn't trivial" (Zeke, 31 December 2026). Done on the Logic board, which replaces this one: To CL86T driver (J403), 10 pins in the driver's order (`../drive-logic-revA/README.md`).

- **Try an octal buffer with inputs on one side and outputs on the other** in place of U1, such as the SN74AHCT245DW already on hand (`control/orders/digikey-parts-owned.md`). STEP, DIR and ENA could then run straight through, which would remove the DIR link (L1). Check its output current against the CL86T's optocoupler inputs first.

- **Give four pad-to-track gaps more room** (`control/pcb/CLAUDE.md`, Layout; `docs/gap-check.txt`). These are the gaps the 1/32" end mill cuts alone; move each track to 1.3 mm or more from the pad. There is open board beside all four. R10's two are the pair that bridged (Errata); the other two were not bridged on the milled board.

  | Gap, mm | Pad | Track | At (x, y) |
  |---|---|---|---|
  | 0.81 | +3V3 (R2 pin 1) | ENA | 13, 15 |
  | 0.93 | POT_WIPER (R10 pin 1) | +3V3_SENS | 33, 46 |
  | 1.00 | +5V_DRV (F1 pin 2) | STEP | 35, 5 |
  | 1.02 | STEER_POT (R10 pin 2) | +3V3_SENS | 31, 46 |

- **No gap band to route around.** The first idea, keeping every gap between two nets out of 0.9 to 1.2 mm, is dropped: the bridge came from the 1/32" end mill in one kind of place, not from that width of gap. A trial on 4 December 2026 gave a scratch copy of the router a forbidden band (no other net's copper 0.85 to 1.25 mm from a track or pad) and routed rev A's placement. With rev A's hand-placed waypoints, which were set for the old spacing, 40 connections failed. With no waypoints at all, the old rule left 9 connections unrouted and 37 gaps in the band; the band rule left 13 unrouted and 1 gap in the band. So the rule can be routed to, at the cost of redoing the waypoints, and it makes the router's job somewhat harder. The router change is not in this folder.

- **Pull the outline in and the parts together.** Rev A is 70 x 58 mm with its parts on 9 % of it, and on 13 % of the area the parts themselves span (`../tools/board_fill.py`, 4 December 2026; M1 is 19 % and 25 %). The bottom 9.6 mm is empty, and R10 and C4 sit 7.4 mm from any other part. From Core (J20) is 27.4 mm long, and To CL86T (J3) with To angle pot (J4) below it come to about the same, so roughly 42 x 36 mm is an estimate of where it could land. That figure has not been laid out. Start there and grow it if it will not route with rev A's five links (`control/pcb/CLAUDE.md`, Sizing). The alarm LED (D1) and in-position LED (D2) each sit about 1 mm from their resistor (R6, R9) on a different net; open those to 1.5 mm.

- **Turn From Core (J20) to match Core's Steering connector (J12).** Run it up M4's left edge with pin 1 at the bottom, as M3 rev B's M1 connector (J60) does, keeping J12's pin order. Turned a quarter-turn clockwise, M4 then sits below M1 the same way as M3 and takes a straight 1:1 cable with no cross or flip (`control/pcb/CLAUDE.md`, Parts and connectors). Where M4 goes in the enclosure is not decided yet; check the cable path against it before routing.

## Regenerating

`tools/build.sh` rewrites the footprints, schematic, board and every file under `docs/` and `fab/`, and runs ERC, the net checks, DRC with schematic parity, the link-pad clearance check and the one-tree check. It overwrites the schematic and the board, so use it only until they have been edited in KiCad, and check first that KiCad does not have the project open (`pgrep -lf eeschema`, `pgrep -lf pcbnew`). `tools/build.sh --sch` stops after the schematic.
