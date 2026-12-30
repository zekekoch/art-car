# Drive controller: Outputs board, rev A

**Status:** laid out 28 December 2026 in a cloud session (KiCad 7), and laid out again the same day to the layout rules Zeke set on the Logic board. Not milled. Builds clean on the Mac (KiCad 10, 29 December 2026; see the checks below). On 30 December B− got its own connector, Sevcon B− (J364), and the throttle joined Sevcon signals (J363). Next: a Mac build of that change, then mill.

One of two boards that replace M1 to M5. It holds everything that touches the traction battery or motor current: M3 Sevcon and M5 Brake, the power entry, and the 5 V converter for both boards. The Logic board (M1 Core, M2 Safety, M4 Steering) sits to its left, joined by one 16-wire ribbon. Why two boards, and how the parts were split: `../drive-two-board/README.md`.

104 x 75 mm, copper on one side, no wire links. The 4 mm isolation gap runs straight from top to bottom, centred 77.8 mm from the left edge; everything right of it is the battery side.

References: 3xx parts come from M3 rev B and 5xx from M5 rev B, with the old number in the last two digits (R507 is M5's R7). Numbers under 100 are the power entry and new parts.

## What changed from M3 rev B and M5 rev B

- **Power in (J1) is here**, with M1's two OR-ing diodes, clamp and bulk capacitor, so the brake current never crosses between the boards.
- **The 5 V converter (U2, TSR 1-2450) moved here from M1** (Zeke, 28 December 2026). No 12 or 24 V reaches the Teensy's board. The supply reading is divided by 11 here (R1, R2).
- **Its own 3.3 V**, from two MCP1700s: U1 for the brake side, U3 for the throttle isolator. Two, because one would have needed another crossing of the board.
- **Throttle by filtered PWM** (U301 ISO7710F, U307 MCP6002) in place of the MCP4725 breakout.
- **No CAN parts.** The Sevcon's CAN goes to its own breakout.
- **Connectors shrink to the wires that leave them:** Sevcon signals (J363) 5 pins, Sevcon B− (J364) 2 pins, Power in (J1) 4, To actuator motor (J533) 2.
- **B− has its own connector (J364)**, apart from the signals (Zeke, 30 December 2026): it goes to the Sevcon's B− power terminal, not to the 23-way plug. The throttle moved into Sevcon signals (J363) so that no connector has an empty pin.
- **Sevcon signals (J363) has its own pin order**, so that its four contact tracks run straight to U305 and U306.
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
| Sevcon signals (J363), right edge | Molex SL 5 (70543-0004) | 1 THROTTLE, 2 REV_A, 3 FS1_A, 4 FS1_RTN, 5 FWD_A | Sevcon pins 19, 11, 3 and 18 for THROTTLE, REV_A, FS1_A and FWD_A (`docs/vehicle-facts.md`). FS1_RTN goes to the e-stop |
| Spare contact (J366), right edge, optional | Molex SL 2 (70543-0001) | 1 SPARE_A, 2 SPARE_B | nothing yet |
| Sevcon B− (J364), right edge | Molex SL 2 (70543-0001) | 1 ISO_GND, 2 ISO_GND | pin 1 to the Sevcon's B− power terminal; pin 2 from the e-stop, the other end of FS1_RTN |
| Spare command (J365), bottom edge | 0.1 in header, 2 pins | 1 SPARE_IN, 2 GND | drives the spare contact, 3.3 or 5 V |

FWD and REV have no return wire: their contacts close to ISO_GND, which reaches the Sevcon's B− through Sevcon B− (J364 pin 1). **Without that wire FWD, REV, FS1 and the throttle do nothing.** Sevcon B− (J364) and Spare contact (J366) are both 2-pin SL, so label the plugs (`docs/connector-labels.pdf`).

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

The battery side has no test pins: its readings are taken at Sevcon signals (J363), with the black lead on Sevcon B− (J364).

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

**Throttle.** The Teensy's PWM (about 36.6 kHz, 12 bits) crosses U301. R330 with C330 and R331 with C331 filter it at about 1.6 kHz each, U307 buffers it, R332 feeds the Sevcon. R332, C306 and R305 sit at the connector pin (J363 pin 1), and ISO_GND's track along the edge passes between R332's pads. The idle and full-throttle levels measured on the car, 0.50 V and 1.44 V, are 10 % and 29 % duty. U301's F version holds its output low when its input is open or its logic side loses power.

## Grounds and 0 Ω jumpers

Ten 0 Ω parts carry a net across other tracks: seven 2512, and 1210 where only one track has to pass. Each side has its own net name because KiCad would otherwise ask for copper between them. The board does not work with any of them missing.

| Jumper | Size | Joins | Over |
|---|---|---|---|
| JP501 | 2512 | GND to GND_B (brake logic) | DIR_IN, PWM_IN, OVERRIDE, FLT_J |
| JP502 | 2512 | GND_S (supply) to GND_B | +5V, BRAKE_CS |
| JP503 | 2512 | PGND to GND_S | VM |
| JP504 | 2512 | +5V_SAFE to +5V_SAFE_I | BRAKE_FAULT, GND |
| JP505 | 2512 | +5V to +5V_I (Sevcon side) | +5V_SAFE, FWD, FS1, REV, SPARE |
| JP506 | 2512 | GND_S to GND_I (Sevcon side) | +5V_SAFE, FWD, FS1, REV, SPARE |
| JP507 | 2512 | FLT to FLT_J | +5V, GND |
| JP508 | 1210 | GND_S to GND_R (U1) | +5V |
| JP509 | 1210 | GND_I to GND_U3 (U3, U301) | +5V |
| JP510 | 1210 | GND_I to GND_K (C6, Spare command) | +5V |

**PGND meets logic ground at JP503**, beside the driver's ground pins, and also inside the driver, as on M5. JP503 is needed because the 5 V converter's return must work with the driver unplugged. Motor current stays in the 1.4 mm PGND copper: the two joints are close together, so there is little voltage to push it round through the logic ground.

ISO_GND is the Sevcon's B−. It joins none of these.

## Track widths

Each net keeps one width from end to end, so no track changes width anywhere on this board. `../tools/check_tracks.py` checks that.

| Width | Nets | Why |
|---|---|---|
| 1.4 mm | VM, PGND, +24V_IN, +12V_IN, BRAKE_M+, BRAKE_M− | The brake motor's current, limited to about 5.6 A by R507. In 35 µm copper that is a calculated 40 °C rise if it is held (IPC-2221, outer layer); stalls are short. Supply to driver and back is about 23 mΩ, so 0.13 V |
| 0.8 mm | +5V, +5V_I | Up to 1 A, the converter's limit. 8 mΩ from U2 to To Logic (J2 pin 4) |
| 0.6 mm | GND, GND_B, GND_S, GND_I | The way back for that current. 52 mΩ plus two jumpers from To Logic (J2) to U2 |
| 0.4 mm | everything else, including ISO_GND, GND_R, GND_U3 and GND_K | Tens of milliamps at most |

## Sizing

- **Parts:** 2,012 mm² of pad area. At 25 % that asks for 8,048 mm²; 104 x 75 is 7,800 mm² (26 %).
- **Height:** 75 mm, to match the Logic board's edge with both J2 headers level.
- **Width:** the approved placement was 96 mm. The converter, its capacitors and divider, the second regulator and the jumpers added 8 mm.
- **Blank:** fits a 4 x 5 in blank (101.6 x 127 mm) only with its 104 mm side along the 127 mm side, leaving 11.5 mm a side that way and 13.3 mm the other.
- `docs/board-fill.txt` lists part outlines closer than 1.5 mm. Two places cause most of them. The brake logic is squeezed between To Logic (J2) and the driver, and its resistors sit opposite the driver pins they serve. The Sevcon jumpers sit where the tracks they cross are straight. The gap between two parts is 0.5 mm or more everywhere.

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
| `tools/placement.py`, `tools/routes.txt` | Where the parts go, and the finished tracks. The build lays exactly those tracks |
| `tools/search_routes.sh`, `tools/tidy_routes.sh` | After moving a part: the first finds a complete routing again, the second straightens it |

Holes: 0.8 mm (2), 0.9 (13), 1.0 (52), 1.1 (9), 1.3 (4), 1.4 (6), 3.2 mounting (4).

**Parts not in `control/orders/digikey-parts-owned.md`** are in `../drive-two-board/order-digikey.csv`, except the Pololu driver (Zeke has it) and the header pins and socket strips for it.

## What has and has not been checked

Done here, KiCad 7.0.11:

- DRC: 0 errors, 0 unconnected pads. The 142 entries are 98 library notes and 44 silkscreen warnings; there is no silkscreen on a milled board.
- `../tools/check_sch_geometry.py`: the sheet's wires make the same connections as the netlist.
- `tools/check_nets.py`: PASS. Every pin connected, To Logic (J2) as agreed, the jumpers join exactly the nets they should with no loop, and no net on both sides of the isolation gap except through U301, U305, U306 and PS301.
- Copper on the battery side is 4.0 mm or more from the logic side, measured on the finished tracks. Under PS301 the gap is the space between its own pins 2 and 3.
- `../tools/check_gaps.py --strict`: 0 gaps. On 29 December 2026 D2, C4 and TP502 moved by 0.4 mm or less to open three.
- The tracks come out the same whatever order KiCad lists a footprint's pads in, tested with four other orders.
- Every track runs horizontally, vertically or at 45°, with rounded corners, and no net changes width (`../tools/check_tracks.py`: 0 faults, 0 changes).

The change of 30 December (J363, J364, J366, R332, C306, R305 and the battery side's tracks) has been checked on KiCad 7 only.

On the Mac (KiCad 10), 29 December 2026, before that change: ERC 0 violations, 0 unrouted, 0 unconnected, 0 schematic parity issues, 0 mill gaps. The DRC's 78 entries, none of them about copper:

- 68 `lib_footprint_mismatch`: the build changes the library's parts on purpose (square surface-mount pads, reference text off the silkscreen).
- 9 `silk_over_copper`: there is no silkscreen on a milled board.
- 1 `courtyards_overlap`: the keep-out outlines of JP504 and R515 overlapped by 0.01 mm at a corner. JP504 has since moved 0.05 mm away; the tracks' routes are the same. That move has only been built on KiCad 7.

An earlier Mac build that day left 7 connections open, because KiCad 10 lists the Pololu driver's (U502) pads in another order than KiCad 7. `make_pcb.py` now sorts them.

## Bench test

The steps, with the expected reading at each point, are on the site page: [plan/control/outputs-board.html, Bring-up](../../../plan/control/outputs-board.html#bring-up). Record results below.

## Unverified

- **Throttle input resistance** (Sevcon pin 19 to B−): 89 kΩ, measured on 30 December 2026 with the controller unpowered (`docs/vehicle-facts.md`, Throttle input). Behind R332 (330 Ω) it loses 0.4 % of the signal, so the throttle parts stay as drawn. Not measured with the key on.
- **Throttle filter values.** R330 to R332 and C330, C331, C306 are first guesses. U307's stability with C306 (0.1 µF) behind R332 (330 Ω) has not been measured.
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

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the schematic, the board and every output. It overwrites edits made in KiCad. The tracks come from `tools/routes.txt`; some of them (power, +5V and the grounds) were drawn by hand, and `tools/tidy_routes.sh` may change those. Connector labels: `uv run --with reportlab scripts/make_connector_labels.py --board outputs`, from the repo's root.
