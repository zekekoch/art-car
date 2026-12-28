# Drive controller: Outputs board, rev A

**Status:** laid out 28 December 2026 in a cloud session (KiCad 7). Not milled. Before milling: a clean `tools/build.sh` on the Mac (ERC, DRC with schematic parity, `check_gaps.py --strict`), and the throttle input resistance (Sevcon pin 19 to B−, key off), which decides the throttle filter values.

One of two boards that replace M1 to M5. It holds everything that touches the traction battery or motor current: M3 Sevcon and M5 Brake, the power entry, and the 5 V converter for both boards. The Logic board (M1 Core, M2 Safety, M4 Steering) sits to its left, joined by one 16-wire ribbon. Why two boards, and how the parts were split: `../drive-two-board/README.md`.

104 x 75 mm, copper on one side, no wire links. The 4 mm isolation gap runs straight from top to bottom, centred 77.8 mm from the left edge; everything right of it is the battery side.

References: 3xx parts come from M3 rev B and 5xx from M5 rev B, with the old number in the last two digits (R507 is M5's R7). Numbers under 100 are the power entry and new parts.

## What changed from M3 rev B and M5 rev B

- **Power in (J1) is here**, with M1's two OR-ing diodes, clamp and bulk capacitor, so the brake current never crosses between the boards.
- **The 5 V converter (U2, TSR 1-2450) moved here from M1** (Zeke, 28 December 2026). No 12 or 24 V reaches the Teensy's board. The supply reading is divided by 11 here (R1, R2).
- **Its own 3.3 V**, from two MCP1700s: U1 for the brake side, U3 for the throttle isolator. Two, because one would have needed another crossing of the board.
- **Throttle by filtered PWM** (U301 ISO7710F, U307 MCP6002) in place of the MCP4725 breakout.
- **No CAN parts.** The Sevcon's CAN goes to its own breakout.
- **Connectors shrink to the wires that leave them:** Sevcon switches (J363) 4 pins, Sevcon throttle (J364) 2 pins, Power in (J1) 4, To actuator motor (J533) 2.
- **Mux and relay-driver channels were reassigned** so the board routes on one side (see below).
- C303 is an electrolytic, not the 1206 ceramic the placement study had: the LP2950 needs some series resistance in its output capacitor and can oscillate with a ceramic.
- 1 k resistors in series with BRAKE_FAULT (R516), NEUTRAL (R517) and the spare command (R334).

## Connectors

Pin 1 is the square pad. Every cable connector is on an edge with its latch side out.

| Connector | Part | Pins, in order | Goes to |
|---|---|---|---|
| To Logic (J2), left edge | 2 x 8 box header, 3M N2516-6002RB | table below | Logic board's J2, pin 1 to pin 1, 16-wire ribbon |
| Power in (J1), top edge | Mini-Fit Jr. 2 x 2 (0039281043) | 1 PGND, 2 +24V_IN, 3 PGND, 4 +12V_IN | 24 V and 12 V supplies, each through its own inline fuse, 16 AWG |
| To actuator motor (J533), top edge | Mini-Fit Jr. 2 x 1 (0039281023) | 1 BRAKE_M+, 2 BRAKE_M− | PA-14P motor, 16 AWG |
| Sevcon switches (J363), right edge | Molex SL 4 (70543-0003) | 1 FS1_A, 2 FS1_RTN, 3 REV_A, 4 FWD_A | Sevcon switch inputs (`docs/vehicle-facts.md`); FS1_RTN goes through the e-stop to B− |
| Spare contact (J366), right edge, optional | Molex SL 2 (70543-0001) | 1 SPARE_A, 2 SPARE_B | nothing yet |
| Sevcon throttle (J364), right edge | Molex SL 2 (70543-0001) | 1 THROTTLE, 2 ISO_GND | throttle input (Sevcon pin 19) and the Sevcon's B− |
| Spare command (J365), bottom edge | 0.1 in header, 2 pins | 1 SPARE_IN, 2 GND | drives the spare contact, 3.3 or 5 V |

FWD and REV have no return wire: their contacts close to ISO_GND, which reaches the Sevcon's B− through Sevcon throttle (J364 pin 2). **Without that wire FWD and REV do nothing.**

### To Logic (J2)

This is the table for both boards, settled between them on 28 December 2026. Odd pins are the left column, pin 1 at the top, 42.11 mm below the board's top edge.

| Pin | Net | Direction | Pin | Net | Direction |
|---|---|---|---|---|---|
| 1 | THROTTLE_PWM | from Teensy | 2 | SUPPLY_SENSE | to Teensy, VM / 11 |
| 3 | BRAKE_CS | to Teensy | 4 | +5V | to Logic, all of its 5 V |
| 5 | BRAKE_PWM | from Teensy | 6 | NEUTRAL | from Safety |
| 7 | BRAKE_DIR | from Teensy | 8 | APPLY | from Safety |
| 9 | BRAKE_FAULT | to Teensy | 10 | +5V_SAFE | from Safety |
| 11 | REV | from Teensy | 12 | GND | |
| 13 | FS1 | from Teensy | 14 | GND | |
| 15 | FWD | from Teensy | 16 | GND | |

`tools/check_nets.py` checks this board against the table, and against the Logic board's netlist (`../drive-logic-revA/docs/netlist.net`).

J2's pads are 1.34 mm along the column so that a 0.4 mm track passes between two pins. That leaves a 0.17 mm copper ring above and below each 1.0 mm hole and 0.5 mm at the sides. `tools/set_rules.py` allows it.

## Test pins

One 0.1 in header pin each, on the top side, with room for a 1 x 1 jumper-wire housing as a cap.

| Test pin | Net | Use |
|---|---|---|
| GND (TP501) | GND | meter black lead for logic readings |
| +5V (TP502) | +5V | U2's output; source for the jumper wire |
| +3V3 (TP503) | +3V3 | U1's output; source for the throttle test |
| APPLY (TP505) | APPLY | jumper to +5V to extend, ribbon unplugged |
| NEUTRAL (TP506) | NEUTRAL | jumper to +5V to retract, ribbon unplugged |
| VM (TP507) | VM | supply after the diodes |
| PGND (TP508) | PGND | black lead for VM and the motor |
| BRAKE_M+ (TP509), BRAKE_M− (TP510) | motor outputs | meter the motor drive |

The battery side has no test pins: its readings are taken at Sevcon throttle (J364) and Sevcon switches (J363).

## How it works

The drawing is `docs/circuit.svg`; its notes explain each stage.

**Brake override.** U501 (74HCT157) picks who drives the Pololu driver (U502). Select is OVERRIDE, which is APPLY or NEUTRAL through D501 and D502.

| APPLY | NEUTRAL | Driver PWM | Driver DIR | Result |
|---|---|---|---|---|
| low | low | Teensy | Teensy | normal braking |
| high | low | held on | low | extend at the current limit (brake on) |
| any | high | held on | high | retract to the internal limit switch (brake off) |

| U501 channel | Select low (Teensy) | Select high (override) | Output |
|---|---|---|---|
| 4 | PWM_IN (U501 pin 14) | +5V (U501 pin 13) | PWM_DRV (U501 pin 12) |
| 3 | DIR_IN (U501 pin 11) | NEUTRAL_B (U501 pin 10) | DIR_DRV (U501 pin 9) |
| 1 and 2 | inputs tied to neighbouring nets | | not used (U501 pins 4 and 7 open) |

DIR high makes BRAKE_M+ positive, and that must retract the actuator. If it extends, swap the two motor wires at To actuator motor (J533).

**Current limit (R507).** Limit in amps = (VREF − 0.05 V) / 0.04. 22 k is a placeholder: M5 rev A read 0.275 V, about 5.6 A.

**Sevcon switches.** U304 (ULN2003) pulls the relay LEDs low; the LEDs are fed from +5V_SAFE, so when Safety removes it every contact opens whatever the Teensy commands.

| Signal | U304 in, out | LED resistor | Relay | Contact |
|---|---|---|---|---|
| FWD | pins 7, 10 | R320 | U305 pins 3, 4 | FWD_A to ISO_GND |
| FS1 | pins 5, 12 | R322 | U305 pins 1, 2 | FS1_A to FS1_RTN |
| REV | pins 3, 14 | R321 | U306 pins 3, 4 | REV_A to ISO_GND |
| SPARE | pins 1, 16 | R323 | U306 pins 1, 2 | SPARE_A to SPARE_B |

U304's unused outputs (pins 11, 13, 15) sit on +5V_SAFE because the copper passes them; their inputs are open, so they stay off.

**Throttle.** The Teensy's PWM (about 36.6 kHz, 12 bits) crosses U301. R330 with C330 and R331 with C331 filter it at about 1.6 kHz each, U307 buffers it, R332 feeds the Sevcon. The idle and full-throttle levels measured on the car, 0.50 V and 1.44 V, are 10 % and 29 % duty. U301's F version holds its output low when its input is open or its logic side loses power.

## Grounds and 0 Ω jumpers

Ten 0 Ω 2512 parts carry a net across other tracks. Each side has its own net name because KiCad would otherwise ask for copper between them. The board does not work with any of them missing.

| Jumper | Joins | Over |
|---|---|---|
| JP501 | GND to GND_B (brake logic) | BRAKE_FAULT, OVERRIDE, PWM_IN, DIR_IN |
| JP502 | GND_S (supply) to GND_B | +5V, BRAKE_CS |
| JP503 | PGND to GND_S | VM |
| JP506 | GND to GND_I (throttle isolator) | +5V_SAFE, FWD, FS1, REV |
| JP508 | GND_S to GND_R (U1) | +5V |
| JP510 | GND_I to GND_K (relay driver) | +5V |
| JP505 | +5V to +5V_I | +5V_SAFE, FWD, FS1, REV |
| JP509 | +5V_I to +5V_U3 | GND |
| JP504 | +5V_SAFE to +5V_SAFE_I | BRAKE_FAULT, GND |
| JP507 | FLT to FLT_J | +5V, GND |

**PGND meets logic ground at JP503**, beside the driver's ground pins, and also inside the driver, as on M5. JP503 is needed because the 5 V converter's return must work with the driver unplugged. Motor current stays in the 1.4 mm PGND copper: the two joints are close together, so there is little voltage to push it round through the logic ground.

ISO_GND is the Sevcon's B−. It joins none of these.

## Sizing

- **Parts:** 2,045 mm² of pad area. At 25 % that asks for 8,180 mm²; 104 x 75 is 7,800 mm² (26 %).
- **Height:** 75 mm, to match the Logic board's edge with both J2 headers level.
- **Width:** the approved placement was 96 mm. The converter, its capacitors and divider, the second regulator and the jumpers added 8 mm.
- **Blank:** fits a 4 x 5 in blank (101.6 x 127 mm) only with its 104 mm side along the 127 mm side, leaving 11.5 mm a side that way and 13.3 mm the other.
- `docs/board-fill.txt` lists parts closer than the 1.5 mm rule. They are in the brake logic, where the four tracks between JP501's pads fix the positions, and beside the driver. The tightest on different nets is 0.7 mm: R501 to R517, and R516 to JP504. R508 and R509 are also 0.7 mm apart, but their near pads are the same net.

## Files

| File | What |
|---|---|
| `drive-outputs-revA.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | The board. Generated: change `tools/`, not these |
| `fab/` | Mill files: copper and outline (`.gbr`), drill (`.xln`, and the same as `.txt`) |
| `docs/circuit.svg` | The circuit redrawn for reading |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Where each part goes |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Every track, part and pin named, for probing |
| `docs/board.svg`, `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Copper and parts |
| `docs/connector-labels.pdf` | Labels for the three SL housings, 1/2 in DYMO tape |
| `docs/bom.csv`, `docs/netlist.net` | Parts and netlist |
| `docs/net-check.txt`, `docs/drc-report.txt`, `docs/gap-check.txt`, `docs/board-fill.txt` | Check outputs |
| `tools/placement.py`, `tools/route_order.txt` | Where the parts go and how the tracks run |

Holes: 0.8 mm (2), 0.9 (13), 1.0 (52), 1.1 (8), 1.3 (4), 1.4 (6), 3.2 mounting (4).

**Parts not in `control/orders/digikey-parts-owned.md`** are in `../drive-two-board/order-digikey.csv`, except the Pololu driver (Zeke has it) and the header pins and socket strips for it.

## What has and has not been checked

Done here, KiCad 7.0.11:

- DRC: 0 errors, 0 unconnected pads. The 142 entries are 98 library notes and 44 silkscreen warnings; there is no silkscreen on a milled board.
- `tools/check_nets.py`: PASS. Every pin connected, To Logic (J2) as agreed, the jumpers join exactly the nets they should with no loop, and no net on both sides of the isolation gap except through U301, U305, U306 and PS301.
- Copper on the battery side is 4.0 mm or more from the logic side, measured on the finished tracks. Under PS301 the gap is the space between its own pins 2 and 3.
- `../tools/check_gaps7.py`, a stand-in for `check_gaps.py`: 0 gaps.

Not done, needs the Mac (KiCad 10): ERC, DRC against the schematic, `check_gaps.py --strict`, `docs/erc-report.txt` and `docs/schematic.pdf`.

## Bench test

The steps, with the expected reading at each point, are on the site page: [plan/control/outputs-board.html, Bring-up](../../../plan/control/outputs-board.html#bring-up). Record results below.

## Unverified

- **Throttle input resistance** (Sevcon pin 19 to B−). R330 to R332 and C330, C331, C306 are first guesses. U307's stability with C306 (0.1 µF) behind R332 (330 Ω) has not been measured.
- **R507**, until the PA-14P's stall current is measured.
- **1.4 mm tracks at stall current**, as on M5.
- **VM above 36 V.** U2 is rated to 36 V in, and SUPPLY_SENSE reaches 3.27 V there. D3 clamps at about 53 V, so a spike between the two can exceed both. M1 had the same parts.
- **+5V through one ribbon wire** to the Logic board: measure the drop with the Teensy running.
- **M2's APPLY and NEUTRAL outputs** carrying the override LED's 2.5 mA, as on M5.

## Test log

Nothing milled yet.

## Errata

None known.

## Next rev

Nothing owed yet.

## Regenerating

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the schematic, the board and every output. It overwrites edits made in KiCad. Connector labels: `uv run --with reportlab scripts/make_connector_labels.py --board outputs`, from the repo's root.
