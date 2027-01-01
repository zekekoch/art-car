# Drive controller: Logic board, rev A

**Status:** laid out 28 December 2026 in a cloud session; To CL86T driver (J403) changed to one pin per driver terminal on 31 December 2026 (Zeke). Not milled. **That change has not been built on the Mac yet:** run `tools/build.sh` there before milling. The layout before it ran clean on the Mac (KiCad 10) on 29 December 2026. The Teensy's pins changed, so M1's sketches need the pin table below before they can run here.

One of two boards that replace M1 to M5. It holds everything at logic level: M1 Core (Teensy 4.1, control-box CAN, lights link), M2 Safety (loop and ATtiny watchdog), M4 Steering (CL86T interface) and both pot inputs. The Outputs board (`../drive-outputs-revA/`) sits to its right, joined by one 16-wire ribbon, and supplies this board's 5 V. No 12 or 24 V reaches this board. Why two boards, and how the parts were split: `../drive-two-board/README.md`.

115 x 75 mm, copper on one side, no wire links and thirteen 0 Ω jumpers.

References: M1's parts keep their numbers, M2's are 2xx and M4's 4xx (R401 is M4's R1). R16 to R19, C16 and C17 are the two pot filters, from M4 and M5. R20 and JP2 to JP14 are new.

## What changed from M1, M2 and M4

- **The connectors between modules are gone**, and so are M1's power entry, 5 V converter, supply dividers and I2C pull-ups. +5V arrives on To Outputs (J2 pin 4).
- **One supply reading, not two.** SUPPLY_SENSE is VM divided by 11, taken after the two power diodes on the Outputs board. M1 read the 24 V and 12 V inputs separately (its R1 to R4), so its firmware could tell which one was present; this one cannot.
- **Teensy pins reassigned** so the tracks leave the Teensy in the order their parts lie. Only the two CAN pins are where M1 has them; use the table below.
- **R20 (1 k) between the Teensy's heartbeat pin and the ATtiny.** The two chips run from different voltages; the resistor limits what a fault on the ATtiny side can push into the Teensy. M5 rev A lost a Teensy that way.
- **The actuator pot's low end is logic ground**, not M5's separate sense ground.
- Surface-mount D4, Q1, U3, Q201, Q202, F1, F201 and F401 in place of through-hole ones. The ATtiny stays a DIP in a socket, so it can be swapped or programmed off the board.

## Connectors

Pin 1 is the square pad (on Spare Teensy pins (J21) it is the pad nearest the steering buffer (U401)). Every cable connector is on an edge with its latch side out; seen from outside the board, pin 1 is at the left.

| Connector | Part | Pins, in order | Goes to |
|---|---|---|---|
| Control box (J6), top edge | Molex SL 4 (70543-0003) | 1 +5V_CTRL, 2 GND, 3 CTRL_CANH, 4 CTRL_CANL | control box, as M1's |
| Lights link (J8), top edge | Molex SL 2 (70543-0001) | 1 LIGHTS_TX_P, 2 LIGHTS_TX_N | optocoupler on the lights board; no shared ground |
| To angle pot (J16), top edge | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 STEER_WIPER, 3 GND | steering angle pot |
| To actuator pot (J17), top edge | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 ACT_WIPER_J, 3 GND | PA-14P's pot |
| E-stop pole 2 (J209), top edge | Molex SL 2 (70543-0001) | 1 LOOP_B, 2 LOOP_C | second normally-closed e-stop contact |
| Neutral switch (J207), top edge | Molex SL 3 (70543-0002) | 1 LOOP_A, 2 LOOP_B, 3 NEUTRAL_J | neutral switch: closed 1 to 2 in drive, NEUTRAL_J fed in neutral, as M2's |
| To CL86T driver (J403), bottom edge | Molex SL 10 (70543-0009) | 1 +5V_DRV, 2 STEP_N, 3 +5V_DRV, 4 DIR_N, 5 +5V_DRV, 6 ENA_N, 7 INPOS_IN, 8 GND, 9 ALARM_IN, 10 GND | CL86T, one wire per terminal: [table below](#to-cl86t-driver-j403) |
| To Outputs (J2), right edge | 2 x 8 box header, 3M N2516-6002RB | [table in the Outputs README](../drive-outputs-revA/README.md#to-logic-j2) | Outputs board's J2, pin 1 to pin 1, 16-wire ribbon |
| AVR ISP (J243), inboard beside the ATtiny | 0.1 in header, 2 x 3 | 1 MISO, 2 +5V, 3 SCK, 4 MOSI, 5 RESET, 6 GND | USBtinyISP, only to flash the ATtiny |
| Spare Teensy pins (J21), beside the Teensy's lower row | 0.1 in header, 1 x 17 | see [Spare Teensy pins](#spare-teensy-pins) | nothing yet: for additions |

### To CL86T driver (J403)

One wire per driver terminal and no branches, in the order printed on the driver (Zeke, 31 December 2026: "making branched cables isn't trivial"). M4's To CL86T (J3) has 7 pins for the same ten terminals, so **M4's cable does not fit here**. The order was read from Zeke's photo of the driver on the car (3 December 2026). Housing: Molex SL 10 (50-57-9410).

| J403 pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Net | +5V_DRV | STEP_N | +5V_DRV | DIR_N | +5V_DRV | ENA_N | INPOS_IN | GND | ALARM_IN | GND |
| CL86T terminal | PUL+ | PUL− | DIR+ | DIR− | ENA+ | ENA− | PEND+ | PEND− | ALM+ | ALM− |

On the driver, PUL+ to ENA− is one 6-way plug-in terminal block and PEND+ to ALM− is the 4-way block beside it. Its settings are in `../drive-steering-m4/README.md`.

The Teensy's USB socket faces the left edge with nothing tall in front of it.

J243's pads leave a 0.15 mm copper ring on the side facing the other row, so that a track passes between the rows; the outer side has a full pad. The J2 pads have 0.3 mm. DRC lists J243's six rings as `annular_width`; they are intended. Solder them first, while the area is clear.

## Teensy pins

| Teensy pin | Signal | M1 rev A's pin | Goes to |
|---|---|---|---|
| 2, 4, 3 | STEP, DIR, ENA | 6, 7, 8 | steering buffer (U401), active low |
| 9 | INPOS | 10 | from the CL86T |
| 11 | ALARM | 9 | from the CL86T |
| 13 | THROTTLE_PWM | none | To Outputs (J2 pin 1). Also the Teensy's own LED |
| 14 (A0) | SUPPLY_SENSE | 17 and 20, one per supply | VM / 11, from the Outputs board |
| 15 | NEUTRAL_3V3 | 33 | high in neutral |
| 16 | SAFE_OK_3V3 | 32 | high while +5V_SAFE is up |
| 17 | HB_T | 28 | heartbeat to the ATtiny, through R20 |
| 18 (A4) | BRAKE_POT | 15 | actuator pot |
| 19 (A5) | STEER_POT | 27 | steering angle pot |
| 20 | LIGHTS_TX | 29 | lights link transistor (Q1) |
| 22, 23 | CAN_TX, CAN_RX | 22, 23 | CAN1, control box |
| 31 | FWD | 2 | To Outputs (J2 pin 15) |
| 32 | FS1 | 4 | To Outputs (J2 pin 13) |
| 33 | BRAKE_PWM | 11 | To Outputs (J2 pin 5) |
| 34 | BRAKE_DIR | 12 | To Outputs (J2 pin 7) |
| 35 | BRAKE_FAULT | 24 | To Outputs (J2 pin 9) |
| 36 | REV | 3 | To Outputs (J2 pin 11) |
| 38 (A14) | BRAKE_CS | 14 | To Outputs (J2 pin 3) |

M1's SDA and SCL (its pins 18 and 19) and its Sevcon CAN pins (30 and 31) are gone. **Never run an M1 sketch here unchanged:** M1's STEER_POT, STEP and other pins land on different parts, and M1's FWD, REV and FS1 (2, 3, 4) are now the steering outputs.

## Spare Teensy pins

Spare Teensy pins (J21) is there so something can be added later (Zeke, 28 December 2026). Each pin sits straight below the Teensy pad it connects to.

| J21 pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Teensy pin | 5 | 6 | 7 | 8 | 9 (in use: INPOS) | 10 | 11 (in use: ALARM) | 12 | 3.3 V | 24 | 25 | 26 | 27 | 28 | 29 | 30 | GND |

- **3.3 V only.** The Teensy's pins are not 5 V tolerant, and PJRC gives 250 mA as the most to take from its 3.3 V for everything outside it ([Teensy 4.1](https://www.pjrc.com/store/teensy41.html)). For 5 V use +5V (TP2).
- **ALARM and INPOS are live.** Leave J21 pins 5 and 7 alone unless you want to read the CL86T's signals. They are there so the row could stay straight.
- **Not brought out:** Teensy pins 0, 1, 21, 37, 39, 40 and 41. The tracks to To Outputs (J2) and the steering buffer (U401) close them in. Each would need a 0 Ω jumper or a wire; they can still be reached on the Teensy's socket.

## Test pins

One 0.1 in header pin each, on the top side, with room for a 1 x 1 jumper-wire housing as a cap: GND (TP1) and +5V (TP2). The Teensy's own 3.3 V is on Spare Teensy pins (J21 pin 9). The other signals can be reached on connector pins, the Teensy's header pins and the ATtiny's socket.

## How it works

The drawing is `docs/circuit.svg`. Each block is as on the board it came from, and `tools/check_nets.py` compares every shared pin with that board's netlist.

- **Supply.** +5V comes from the converter on the Outputs board. D4 feeds the Teensy, so a USB cable cannot power the 5 V rail. U3 makes 3.3 V for the two pots only, so a shorted pot cable cannot pull down the Teensy.
- **Safety loop.** +5V runs through the loop fuse (F201), the neutral switch and the e-stop to Q202, which passes it on as +5V_SAFE while the ATtiny (U201) holds enable high. +5V_SAFE feeds the relay LEDs on the Outputs board, so losing it opens FWD, REV and FS1. The behaviour, firmware and fuses are M2 rev A's, unchanged: `../drive-safety-m2-revA/README.md`.
- **Steering.** U401 pulls the CL86T's inputs low; pull-ups R401 to R403 keep them off while the Teensy resets.
- **Pots.** Each wiper has 1 k and 0.1 µF, and 1 M to ground so a broken wire reads 0 V.

## Is one ribbon wire enough for the 5 V?

An estimate; measure it at bring-up. The Teensy, CAN, LEDs and logic take a few hundred milliamps. The two 5 V feeds that leave the board, Control box (J6 pin 1) and To CL86T driver (J403 pins 1, 3 and 5), each have a 0.5 A fuse, but the CL86T's inputs take tens of milliamps, and the control box is not designed yet. At a total of 0.7 A, about 200 mm of 28 AWG ribbon and the three ground wires drop about 0.1 V and this board's own tracks and jumpers about as much again. After D4 the Teensy then sees about 4.4 V, against the 3.6 V it needs. One IDC contact is rated 1 A. **If the control box needs more than about 0.3 A, give it its own 5 V.**

## 0 Ω jumpers

On the copper side, in place of wire links. The board does not work with any of them missing.

| Jumper | Size | Joins | Over |
|---|---|---|---|
| JP2 | 2512 | +5V_M to +5V_L (Teensy, CAN, lights, steering) | +3V3_SENS |
| JP3 | 2010 | NEUTRAL to NEUTRAL_J | APPLY, +5V_SAFE, +5V_F |
| JP4 | 2512 | +5V to +5V_F (loop fuse F201) | NEUTRAL, APPLY, +5V_SAFE |
| JP5 | 1210 | CAN_RX to CAN_RXU (U4) | +3V3 |
| JP6 | 2010 | RESET_N to RESET_J (AVR ISP) | GND |
| JP7 | 1210 | ISP_MISO to MISO_J (AVR ISP) | ISP_SCK |
| JP8 | 2512 | GND (To Outputs, To CL86T driver, the board edge) to GND_T (Teensy, U3, U4) | +5V_L |
| JP9 | 2010 | ACT_WIPER to ACT_WIPER_J (To actuator pot) | +5V_M, GND |
| JP10 | 2512 | GND to GND_B (steering buffer U401) | DIR, ALARM_IN, INPOS_IN |
| JP11 | 2010 | ENA_N to ENA_NJ (To CL86T driver) | DIR, GND_B |
| JP12 | 2010 | INPOS_IN to INPOS_INJ (in-position LED D402) | ALARM_IN |
| JP13 | 2010 | +5V_I to +5V_M (ATtiny, U3, TP2) | HEARTBEAT, APPLY |
| JP14 | 2010 | +5V (To Outputs) to +5V_I (AVR ISP) | APPLY, SAFE_OK, NEUTRAL |

All of this board's 5 V except the loop fuse's goes through JP14 and JP13, and the Teensy's ground return goes through JP8. If the Teensy is dead, meter those three first.

JP1 is not one of these: it is the two-pin CAN terminator header.

There are no wire links. The first layout had twelve, and M1, M2 and M4 had 25 between them. Six more jumpers replaced the twelve (Zeke, 28 December 2026) after three changes that let nets pass without crossing: BRAKE_PWM, BRAKE_DIR, BRAKE_FAULT and REV leave the Teensy in the order of their pins on To Outputs (J2), DIR and ENA swapped their Teensy pins and buffer gates, and R213 and R216 moved.

## Sizing

- **Parts:** 2,537 mm² of pad area. At 25 % that asks for 10,148 mm²; 115 x 75 is 8,625 mm² (29 %).
- **Top edge:** six connectors, 17 pins, and two mounting holes. **Left edge:** the Teensy's USB plug. **Bottom edge:** To CL86T driver (J403), which with ten pins no longer fits below the USB plug. It sits 0.25 mm nearer its edge than the top connectors, for the four tracks above it. **Height:** 75 mm, to match the Outputs board with both J2 headers level.
- **Blank:** fits a 4 x 5 in blank (101.6 x 127 mm) with the 115 mm side along the 127 mm side: 6 mm a side that way and 13.3 mm the other.
- To Outputs (J2) sits 2 mm further in than in the placement study, for the three tracks that run down between it and the edge.
- **Pads closer than 1.5 mm** (`docs/board-fill.txt`), the worst at 0.8 mm: JP9 beside the loop LED (D201) and the fault LED (D205), and C203 to the ATtiny. The rest are 0.9 mm or more: the parts packed round the ATtiny (JP6, JP7, J243, R206, R210, R209, R213, Q201, Q202, JP3, JP4 and R208), Spare Teensy pins (J21) beside the Teensy's own row, the filters under the Teensy's pins (C402, C403), U401 and C401 below the Teensy's lower row, JP10 to JP11, C8 and C4. They stay because the tracks between them fix the positions. Solder the surface-mount parts first.
- **Even rows at the Teensy.** The six resistors above it (R13, R16, R18, R20, R5, R7) each stand straight above their pin, in two staggered rows. The five parts below it (C16, C17, R6, R8, C6) stand in one row, 3.3 mm apart, because there is no room for a second row; three of them have one short bend. Both keep 1.5 mm between pads (Zeke, 28 December 2026).

## Track widths

Three widths, one per job. `docs/track-check.txt`, from `../tools/check_tracks.py`, lists every place a track changes width and reports a fault for a track that goes thin and then wide again.

- **5 V (+5V, +5V_I, +5V_M, +5V_L, +5V_F): 0.8 mm** all the way (0.77 mm in the file, for clearance). It does not change width.
- **Ground: 0.6 mm**, and 0.4 mm on branches that have to pass between pads. A branch that has gone thin stays thin to its end.
- **Everything else: 0.4 mm**, including the 5 V feeds after the fuses F1 and F401.

Ground changes width in these four places, all from 0.6 to 0.4 mm:

| Where | What the thin branch feeds |
|---|---|
| Below U4 (CAN transceiver), where the branch leaves the main ground track | R13 to R18's crossing, both pot inputs, U3, and the heartbeat and fault LEDs: a few milliamps |
| C203, at the ATtiny | Down the middle of the ATtiny to AVR ISP (J243) and Q201 |
| Loop LED (D201) | To actuator pot (J17), R19 and C4 |
| Teensy pad 1 | U401 pin 13, an enable input |

The steering buffer's own ground (GND_B, from JP10) is 0.4 mm throughout: it carries tens of milliamps.

## Files

| File | What |
|---|---|
| `drive-logic-revA.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | The board. Generated: change `tools/`, not these |
| `fab/` | Mill files: copper and outline (`.gbr`), drill (`.xln`, and the same as `.txt`) |
| `docs/circuit.svg` | The circuit redrawn for reading |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Where each part goes |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Every track, part and pin named, for probing |
| `docs/board.svg`, `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Copper and parts |
| `docs/connector-labels.pdf` | Labels for the SL housings, 1/2 in DYMO tape |
| `docs/bom.csv`, `docs/netlist.net` | Parts and netlist |
| `docs/net-check.txt`, `docs/drc-report.txt`, `docs/gap-check.txt`, `docs/board-fill.txt` | Check outputs |
| `tools/placement.py`, `tools/jumpers.py` | Where the parts go, and the 0 Ω jumpers |
| `tools/routes.txt` | The finished routing. After a placement change `tools/search_routes.sh` completes it and `tools/tidy_routes.sh` straightens it |

Holes: 0.9 mm (28), 1.0 mm (91), 1.1 mm (27), 3.2 mm (4).

**Parts not in `control/orders/digikey-parts-owned.md`** are in `../drive-two-board/order-digikey.csv`, except the Teensy, its socket strips, a 14-pin DIP socket and the header pins.

## What has and has not been checked

Done here, KiCad 7.0.11:

- DRC (0.4 mm clearance): 0 unconnected pads, 0 clearance violations. On the Mac it gives 83 entries: 74 library notes, one for each copper-side part, whose pads are made plain rectangles for Bantam, and nine to know about. (KiCad 7 gives 132, with 100 library notes and 23 on silkscreen, which a milled board has none of.) The nine are the six thin rings on J243 (Connectors), and three courtyard overlaps: R210 with R209 and with Q202, whose pads are 1.1 mm apart or more, and R407 with JP12, whose nearest pads are on the same net.
- Counts of Mac entries here are from before the J403 change; expect about the same.
- `tools/check_nets.py`: PASS. Every pin shared with M1, M2 and M4 is compared with that board's netlist (`docs/net-check.txt`). The Outputs board's own check compares the two J2 headers: PASS.
- `../tools/check_gaps.py --strict`: 0 gaps.
- Every track runs horizontally, vertically or at 45°, with rounded corners (Zeke, 28 December 2026: the first routing was "jagged" and seemed "kind of random"). Calculated resistance: To Outputs (J2 pin 12) to the Teensy's ground 0.18 Ω, and To Outputs (J2 pin 4) to D4 0.17 Ω, counting 0.02 Ω for each jumper. Track widths are below.
- One tree per net, no loops, no arcs in the copper file.

On the Mac (KiCad 10, 29 December 2026): ERC 0 errors and 3 warnings, that the symbols of the transistors Q1, Q201 and Q202 differ from the library's copy, as on M1 and M2; the board matches the schematic (0 parity issues); 0 unconnected; 0 mill gaps. `docs/erc-report.txt` and `docs/schematic.pdf` come from the Mac's build and are not in the repo yet.

## Bench test

The steps, with the expected reading at each point, are on the site page: [plan/control/logic-board.html, Bring-up](../../../plan/control/logic-board.html#bring-up). Record results below.

## Unverified

- **The +5V drop** through the ribbon and D4 (above).
- **THROTTLE_PWM shares the Teensy's LED pin.** The LED loads it by a few milliamps and flickers with the throttle; the bootloader can blink it while a sketch uploads. The throttle isolator would then see short pulses, but uploading also stops the heartbeat, so FWD, REV and FS1 are open. Check it on the bench.
- **CL86T alarm polarity**, as on M4: D401's colour waits on it.
- **U4 (CAN)** has not been tested on M1 either.

## Test log

Nothing milled yet.

## Errata

None known.

## Next rev

- A header for the unused Teensy pins, which Zeke asked for on 4 December 2026 for M1's next rev. It did not fit on this one; the pins can be reached from the top of the Teensy.

## Regenerating

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the schematic, the board and every output. It overwrites edits made in KiCad. Connector labels: `uv run --with reportlab scripts/make_connector_labels.py --board logic`, from the repo's root.
