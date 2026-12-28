# Drive controller: Logic board, rev A

**Status:** laid out 28 December 2026 in a cloud session (KiCad 7). Not milled. Before milling: a clean `tools/build.sh` on the Mac (ERC, DRC with schematic parity, `check_gaps.py --strict`). The Teensy's pins changed, so M1's sketches need the pin table below before they can run here.

One of two boards that replace M1 to M5. It holds everything at logic level: M1 Core (Teensy 4.1, control-box CAN, lights link), M2 Safety (loop and ATtiny watchdog), M4 Steering (CL86T interface) and both pot inputs. The Outputs board (`../drive-outputs-revA/`) sits to its right, joined by one 16-wire ribbon, and supplies this board's 5 V. No 12 or 24 V reaches this board. Why two boards, and how the parts were split: `../drive-two-board/README.md`.

115 x 75 mm, copper on one side, twelve wire links and seven 0 Ω jumpers.

References: M1's parts keep their numbers, M2's are 2xx and M4's 4xx (R401 is M4's R1). R16 to R19, C16 and C17 are the two pot filters, from M4 and M5. R20 and JP2 to JP9 are new; there is no JP8.

## What changed from M1, M2 and M4

- **The connectors between modules are gone**, and so are M1's power entry, 5 V converter, supply dividers and I2C pull-ups. +5V arrives on To Outputs (J2 pin 4).
- **One supply reading, not two.** SUPPLY_SENSE is VM divided by 11, taken after the two power diodes on the Outputs board. M1 read the 24 V and 12 V inputs separately (its R1 to R4), so its firmware could tell which one was present; this one cannot.
- **Teensy pins reassigned** so the tracks leave the Teensy in the order their parts lie. Only ALARM and the two CAN pins are where M1 has them; use the table below.
- **R20 (1 k) between the Teensy's heartbeat pin and the ATtiny.** The two chips run from different voltages; the resistor limits what a fault on the ATtiny side can push into the Teensy. M5 rev A lost a Teensy that way.
- **The actuator pot's low end is logic ground**, not M5's separate sense ground.
- Surface-mount D4, Q1, U3, Q201, Q202, F1, F201 and F401 in place of through-hole ones. The ATtiny stays a DIP in a socket, so it can be swapped or programmed off the board.

## Connectors

Pin 1 is the square pad. Every cable connector is on an edge with its latch side out; seen from outside the board, pin 1 is at the left.

| Connector | Part | Pins, in order | Goes to |
|---|---|---|---|
| Control box (J6), top edge | Molex SL 4 (70543-0003) | 1 +5V_CTRL, 2 GND, 3 CTRL_CANH, 4 CTRL_CANL | control box, as M1's |
| Lights link (J8), top edge | Molex SL 2 (70543-0001) | 1 LIGHTS_TX_P, 2 LIGHTS_TX_N | optocoupler on the lights board; no shared ground |
| To angle pot (J16), top edge | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 STEER_WIPER, 3 GND | steering angle pot |
| To actuator pot (J17), top edge | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 ACT_WIPER_J, 3 GND | PA-14P's pot |
| E-stop pole 2 (J209), top edge | Molex SL 2 (70543-0001) | 1 LOOP_B, 2 LOOP_C | second normally-closed e-stop contact |
| Neutral switch (J207), top edge | Molex SL 3 (70543-0002) | 1 LOOP_A, 2 LOOP_B, 3 NEUTRAL_J | neutral switch: closed 1 to 2 in drive, NEUTRAL_J fed in neutral, as M2's |
| To CL86T driver (J403), left edge | Molex SL 7 (70543-0006) | 1 +5V_DRV, 2 STEP_N, 3 DIR_N, 4 ENA_N, 5 ALARM_IN, 6 INPOS_IN, 7 GND | CL86T, as M4's; driver settings in `../drive-steering-m4/README.md` |
| To Outputs (J2), right edge | 2 x 8 box header, 3M N2516-6002RB | [table in the Outputs README](../drive-outputs-revA/README.md#to-logic-j2) | Outputs board's J2, pin 1 to pin 1, 16-wire ribbon |
| AVR ISP (J243), inboard beside the ATtiny | 0.1 in header, 2 x 3 | 1 MISO, 2 +5V, 3 SCK, 4 MOSI, 5 RESET, 6 GND | USBtinyISP, only to flash the ATtiny |

The Teensy's USB socket faces the left edge with nothing tall in front of it.

J243's pads leave a 0.15 mm copper ring on the side facing the other row, so that a track passes between the rows; the outer side has a full pad. The J2 pads have 0.3 mm. DRC lists J243's six rings as `annular_width`; they are intended. Solder them first, while the area is clear.

## Teensy pins

| Teensy pin | Signal | M1 rev A's pin | Goes to |
|---|---|---|---|
| 2, 3, 4 | STEP, DIR, ENA | 6, 7, 8 | steering buffer (U401), active low |
| 9 | ALARM | 9 | from the CL86T |
| 11 | INPOS | 10 | from the CL86T |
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
| 33 | REV | 3 | To Outputs (J2 pin 11) |
| 34 | BRAKE_FAULT | 24 | To Outputs (J2 pin 9) |
| 35 | BRAKE_DIR | 12 | To Outputs (J2 pin 7) |
| 36 | BRAKE_PWM | 11 | To Outputs (J2 pin 5) |
| 38 (A14) | BRAKE_CS | 14 | To Outputs (J2 pin 3) |

M1's SDA and SCL (its pins 18 and 19) and its Sevcon CAN pins (30 and 31) are gone. **Never run an M1 sketch here unchanged:** M1's STEER_POT, STEP and other pins land on different parts, and M1's FWD, REV and FS1 (2, 3, 4) are now the steering outputs.

## Test pins

One 0.1 in header pin each, on the top side, with room for a 1 x 1 jumper-wire housing as a cap: GND (TP1), +5V (TP2) and +3V3 (TP3, the Teensy's own 3.3 V). The other signals can be reached on connector pins, the Teensy's header pins and the ATtiny's socket.

## How it works

The drawing is `docs/circuit.svg`. Each block is as on the board it came from, and `tools/check_nets.py` compares every shared pin with that board's netlist.

- **Supply.** +5V comes from the converter on the Outputs board. D4 feeds the Teensy, so a USB cable cannot power the 5 V rail. U3 makes 3.3 V for the two pots only, so a shorted pot cable cannot pull down the Teensy.
- **Safety loop.** +5V runs through the loop fuse (F201), the neutral switch and the e-stop to Q202, which passes it on as +5V_SAFE while the ATtiny (U201) holds enable high. +5V_SAFE feeds the relay LEDs on the Outputs board, so losing it opens FWD, REV and FS1. The behaviour, firmware and fuses are M2 rev A's, unchanged: `../drive-safety-m2-revA/README.md`.
- **Steering.** U401 pulls the CL86T's inputs low; pull-ups R401 to R403 keep them off while the Teensy resets.
- **Pots.** Each wiper has 1 k and 0.1 µF, and 1 M to ground so a broken wire reads 0 V.

## Is one ribbon wire enough for the 5 V?

An estimate; measure it at bring-up. The Teensy, CAN, LEDs and logic take a few hundred milliamps. The two 5 V feeds that leave the board, Control box (J6 pin 1) and To CL86T driver (J403 pin 1), each have a 0.5 A fuse, but the CL86T's inputs take tens of milliamps, and the control box is not designed yet. At a total of 0.7 A, about 200 mm of 28 AWG ribbon and the three ground wires drop about 0.1 V and this board's own 0.4 mm tracks about as much again. After D4 the Teensy then sees about 4.4 V, against the 3.6 V it needs. One IDC contact is rated 1 A. **If the control box needs more than about 0.3 A, give it its own 5 V.**

## 0 Ω jumpers

On the copper side, in place of wire links. The board does not work with any of them missing.

| Jumper | Size | Joins | Over |
|---|---|---|---|
| JP2 | 2512 | +5V to +5V_L (Teensy, CAN, lights, steering) | GND, +3V3_SENS |
| JP3 | 2512 | NEUTRAL to NEUTRAL_J | APPLY, +5V_SAFE |
| JP4 | 2512 | +5V to +5V_F (loop fuse F201) | NEUTRAL, APPLY, +5V_SAFE |
| JP5 | 1210 | CAN_RX to CAN_RXU (U4) | +3V3 |
| JP6 | 2010 | RESET_N to RESET_J (AVR ISP) | +5V, GND |
| JP7 | 1210 | ISP_MISO to MISO_J (AVR ISP) | ISP_SCK |
| JP9 | 2010 | ACT_WIPER to ACT_WIPER_J (To actuator pot) | +5V, GND |

JP1 is not one of these: it is the two-pin CAN terminator header.

## Wire links

Twelve, against 25 on M1, M2 and M4 together. Each is one straight kit jumper (24 AWG) on the plain side, one wire to a hole (0.9 mm holes, 2 mm pads). None crosses another or passes over a part's pins, and the Teensy sits over none of them. Coordinates are mm from the board's top-left corner, seen from the plain side; the numbers are on `docs/populate-top.svg`.

| Link | Net | From | To | Jumper |
|---|---|---|---|---|
| L1 | +5V | 81.6, 14.0 | 81.6, 31.8 | 7 pitches, the 17 mm jumper |
| L2 | GND | 7.6, 28.0 | 15.2, 28.0 | 3 pitches, the 7 mm jumper |
| L3 | APPLY | 77.6, 29.6 | 77.6, 50.0 | 8 pitches, the 20 mm jumper |
| L4 | NEUTRAL | 81.2, 35.6 | 81.2, 50.8 | 6 pitches, the 15 mm jumper |
| L5 | +5V_SAFE | 98.4, 36.8 | 88.2, 54.4 | 8 pitches, the 20 mm jumper |
| L6 | GND | 6.4, 43.2 | 11.6, 62.8 | 8 pitches, the 20 mm jumper |
| L7 | BRAKE_FAULT | 97.2, 52.0 | 92.8, 54.6 | 2 pitches, the 5 mm jumper |
| L8 | APPLY | 77.6, 53.0 | 77.6, 65.6 | 5 pitches, the 12 mm jumper |
| L9 | NEUTRAL | 81.2, 53.6 | 81.2, 68.8 | 6 pitches, the 15 mm jumper |
| L10 | +5V_SAFE | 85.6, 54.4 | 89.6, 69.2 | 6 pitches, the 15 mm jumper |
| L11 | ALARM_IN | 34.4, 59.6 | 49.6, 59.6 | 6 pitches, the 15 mm jumper |
| L12 | DIR_N | 11.2, 66.8 | 29.0, 66.8 | 7 pitches, the 17 mm jumper |

Every link pad is at least 0.8 mm from another net's copper and 1 mm from any surface-mount pad (`tools/make_pcb.py` fails the build otherwise). Most of them are at the right because APPLY, NEUTRAL and +5V_SAFE come from the watchdog at the top and leave on the ribbon's even pins, on the far side of the nine Teensy signals.

## Sizing

- **Parts:** 2,336 mm² of pad area. At 25 % that asks for 9,344 mm²; 115 x 75 is 8,625 mm² (27 %).
- **Top edge:** six connectors, 17 pins, and two mounting holes. **Left edge:** the Teensy's USB plug and To CL86T driver (J403). **Height:** 75 mm, to match the Outputs board with both J2 headers level.
- **Blank:** fits a 4 x 5 in blank (101.6 x 127 mm) with the 115 mm side along the 127 mm side: 6 mm a side that way and 13.3 mm the other.
- To Outputs (J2) sits 2 mm further in than in the placement study, for the three tracks that run down between it and the edge.
- **Pads closer than 1.5 mm** (`docs/board-fill.txt`), the worst at 0.8 mm: JP9 beside the loop LED (D201) and the fault LED (D205), R407 to R408, and C203 to the ATtiny. The rest are 0.9 mm or more: the parts packed round the ATtiny (JP6, JP7, J243, R206, R210, Q202, JP3 and R208), the filters under the Teensy's pins (C16, C402, C403), C8 and C4, and +3V3 (TP3). They stay because the tracks between them fix the positions. Solder the surface-mount parts first.

## Files

| File | What |
|---|---|
| `drive-logic-revA.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | The board. Generated: change `tools/`, not these |
| `fab/` | Mill files: copper and outline (`.gbr`), drill (`.xln`, and the same as `.txt`) |
| `docs/circuit.svg` | The circuit redrawn for reading |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Where each part goes; the wire links are numbered on the top one |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Every track, part and pin named, for probing |
| `docs/board.svg`, `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Copper and parts |
| `docs/connector-labels.pdf` | Labels for the SL housings, 1/2 in DYMO tape |
| `docs/bom.csv`, `docs/netlist.net` | Parts and netlist |
| `docs/net-check.txt`, `docs/drc-report.txt`, `docs/gap-check.txt`, `docs/board-fill.txt` | Check outputs |
| `tools/placement.py`, `tools/jumpers.py` | Where the parts go, and the 0 Ω jumpers |
| `tools/routes.txt` | The finished routing. After a placement change `tools/search_routes.sh` completes it and `tools/tidy_routes.sh` straightens it |

Holes: 0.9 mm (52), 1.0 mm (75), 1.1 mm (24), 3.2 mm (4).

**Parts not in `control/orders/digikey-parts-owned.md`** are in `../drive-two-board/order-digikey.csv`, except the Teensy, its socket strips, a 14-pin DIP socket and the header pins.

## What has and has not been checked

Done here, KiCad 7.0.11:

- DRC (0.4 mm clearance): 0 unconnected pads, 0 clearance violations. Its 125 entries are 94 library notes, 23 silkscreen notes (a milled board has none), the six thin rings on J243 (Connectors), and two courtyard overlaps: R210 with R209 and with Q202, whose pads are 1.1 mm apart or more.
- `tools/check_nets.py`: PASS. Every pin shared with M1, M2 and M4 is compared with that board's netlist (`docs/net-check.txt`). The Outputs board's own check compares the two J2 headers: PASS.
- `../tools/check_gaps7.py`, a stand-in for `check_gaps.py`: 0 gaps.
- Every track runs horizontally, vertically or at 45°, with rounded corners (Zeke, 28 December 2026: the first routing was "jagged" and seemed "kind of random"). Supply resistance is the same as before the tidy to within 4 %.
- One tree per net, no loops, no arcs in the copper file, no wire link over another.

Not done, needs the Mac (KiCad 10): ERC, DRC against the schematic, `check_gaps.py --strict`, `docs/erc-report.txt` and `docs/schematic.pdf`.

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
