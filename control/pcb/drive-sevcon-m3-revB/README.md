# Drive controller M3: Sevcon, one board (rev B)

Rev B, 2 December 2026. Schematic and board laid out in KiCad 10.0.8. Milled and soldered 3 December 2026, with two hand fixes (the ISO_GND link and the DAC breakout's pin order, both below). Bench testing started 3 December 2026 with `docs/m3_bench_test/m3_bench_test.ino`: the isolated supply and the DAC's I2C link work; every step on the board alone passes, and so does the test with M2 (see Test log). Not yet on the car.

This is the one-board M3. It merges two rev A designs:

- `../sevcon-photomos-interface` rev A: the PhotoMOS contacts for FWD, REV and FS1.
- `../drive-sevcon-m3-revA` rev A: the isolated throttle DAC and the optional isolated CAN transceiver.

**Do not fit U3 (ISO1050) or wire the CAN pins on J64.** Measured 3 December 2026: the Sevcon's CAN port is already isolated from B− and is referenced to CAN Ground (Sevcon pin 22). U3's bus side is on ISO_GND (B1−), so it would share no reference with the Sevcon. To read the Sevcon over CAN, wire CAN High (Sevcon pin 8), CAN Low (Sevcon pin 15) and CAN Ground (Sevcon pin 22) to a logic-side transceiver and logic ground, and never tie CAN Ground to B1−. Readings and reasoning: `docs/vehicle-facts.md`, "CAN port is isolated from B−". The rest of the board is unaffected. The next revision drops U3, C7, C8, R6, R7, JP1, J61 and J64 pins 4 and 5.

It is drawn to work with **M1 rev A and M2 rev A as built**. J60 is pin for pin with M1's J11, and J62 with M2's J41. Both rev A folders are unchanged.

- Schematic: `drive-sevcon-m3-revB.kicad_sch`, PDF in `docs/schematic.pdf`. ERC: 0 errors, 0 warnings (`docs/erc-report.txt`)
- Board: `drive-sevcon-m3-revB.kicad_pcb`. DRC with schematic parity: 0 violations, 0 unconnected, 0 parity issues (`docs/drc-report.txt`)
- Circuit redrawn for reading: `docs/circuit.svg`
- Netlist: `docs/netlist.net` (41 parts, 40 nets); parts: `docs/bom.csv`; netlist and isolation checks: `docs/net-check.txt`

An earlier draft gated the LEDs with a 74HCT08, from M2's next-rev plan (`../drive-safety-m2-revA/README.md`, section 1). That plan is deferred and Zeke has no 74HCT08, so the driver is the ULN2003A the PhotoMOS rev A board used.

## Two zones

| Zone | Ground | What is in it |
|---|---|---|
| Logic | GND, the Teensy's ground | U4 (ULN2003A), the PhotoMOS LED sides, U1 side 1, PS1 input, U3 side 1, J60, J61, J62, J65 |
| Battery | ISO_GND = B1−, traction battery negative | The PhotoMOS contacts, U2, A1, U1 side 2, PS1 output, U3 side 2, J63, J64, J66 |

Only U1 (ISO1540), U3 (ISO1050, optional), U5 and U6 (AQW210EHA) and PS1 cross between them. `tools/check_nets.py` confirms this from the netlist, and `tools/make_pcb.py` checks the finished copper.

## Circuit

The numbers match `docs/circuit.svg`.

1. **LED supply and driver.** Each PhotoMOS LED's anode is fed through 330 Ω (R20 to R23) from +5V_SAFE, M2's loop-fed rail: +5 V through F1, the neutral switch, e-stop pole 2 and M2's Q2. Opening either switch, or M2 turning Q2 off, removes the LED supply with no chip on this board involved.
   - U4 (ULN2003A, DIP-16) sinks each LED's cathode when its Teensy command is high. Channels 1, 3, 5 and 7 carry FS1, REV, FWD and SPARE.
   - The Teensy pins connect straight to U4's inputs. Each input has the chip's own 2.7 k series resistor and pull-down, so a floating or unpowered pin reads as off, and nothing can back-power +5V_SAFE through them. M2's self-check, which needs +5V_SAFE low while its enable is low, is unaffected.
   - **Channels 2, 4 and 6 are deliberately unused**, inputs tied to GND and outputs tied to +5V_SAFE, as on the PhotoMOS rev A board. On one copper layer that puts a +5V_SAFE pad between every pair of cathode pads, joined by a track under the chip, so each LED resistor reaches its supply without crossing a cathode track. An off output tied to its own clamp rail carries nothing.
2. **Contacts.** A lit LED closes its PhotoMOS contact, which closes the Sevcon input to B1−.
   - FWD and REV return to ISO_GND on the board.
   - FS1's return leaves on J63 pin 2, goes through e-stop pole 1 and then to B1−, as on rev A.
   - The SPARE channel is a floating contact pair on J66, driven from the optional header J65.
3. **Isolated supply.** PS1 (Murata NME0509SC) makes an isolated 9 V from M1's 5 V. R1 and D1 draw about 10 mA so its output doesn't float high unloaded.
4. **Regulator.** U2 (LP2950-5.0) regulates that to 5.0 V (ISO_5V), the DAC's reference.
5. **I2C isolator.** U1 (ISO1540). Side 1 uses M1's pull-ups; R2 and R3 are the isolated side's.
6. **DAC.** A1 is an MCP4725 breakout on a row of six holes, A0 tied low.
7. **Throttle out.** R4 and C6 filter it. R5 holds THROTTLE at 0 V whenever the isolated side has no power.
8. **CAN: do not fit.** U3 (ISO1050) with C7, C8, R6, R7 and JP1. Leave U3 off and JP1 open; see the note at the top. The passives do nothing without U3.

### PhotoMOS LED current

Datasheet arithmetic; measure it on the bench.

- **Typical:** +5V_SAFE at 4.7 V (about 0.3 V under M1's 5 V, Q2's drop), LED 1.25 V, ULN2003A output 0.9 V: (4.7 − 1.25 − 0.9) / 330 Ω ≈ **7.7 mA**.
- **Worst case:** 4.45 V, 1.5 V and 1.0 V: ≈ **5.9 mA**.
- Panasonic's turn-on is 3.0 mA and its recommended minimum is 5 mA. The rev A board's 390 Ω gives 5.0 mA worst case from +5V_SAFE, so this board uses 330 Ω.
- Four channels on at once draw about 31 mA through M2's Q2 and F1 (100 mA).

## Board

65 x 80 mm, single-sided FR-1, copper on the bottom, M3 holes in the corners. Laid out like M1 Core: through-hole parts go in from the plain side; the 1206 parts, U1, U3, U5 and U6 sit on the copper side. Rules as on M1: 0.4 mm clearance and 0.4 mm tracks throughout, so a 1/64" end mill fits every gap. Drills: 0.8, 0.9, 1.0, 1.1 and 3.2 mm.

The first layout was 100 x 80 mm with a straight gap down the middle. Zeke's sketch of 2 December 2026 put the Sevcon connectors against the PhotoMOS parts and the lower parts further left; this layout follows it.

- **The isolation gap is 4.0 mm of bare board, and it is bent.** Seen from the plain side it runs down beside U5 and U6 (x = 48 to 52 mm), turns left under U4 (y = 36 to 40 mm), then runs down through U1, PS1 and U3 (x = 23 to 27 mm). The logic zone is the top left and a strip down the left edge. The battery zone is the right-hand column and everything below the turn.
- **4 mm is a chosen margin, not a physical limit.** The pack is under 60 V; the gap keeps the Teensy's ground off the traction pack and allows for copper slivers, dust and damp on a hand-milled board. `make_pcb.py` fails the build if any track, pad, wire link or link hole is outside its own zone.
- **Where it is narrower, the part sets it:** 3.0 mm between U1's pad rows (the ISO1540 is a narrow SOIC) and 0.74 mm between PS1's pins 2 and 3, which sit 2.54 mm apart on the converter itself. Beside PS1 the tracks from those two pins leave upward or downward and turn away from the gap within 3.6 mm.
- **U4, U5, U6 and J63 share one 2.54 mm ladder.** Each U4 output is level with the PhotoMOS LED pad it drives, each resistor sits on its own row between them, and J63's pins are level with the contact pads, so those tracks are straight and a few millimetres long.
- **J62 sits straight above U4.** +5V_SAFE and GND drop from its two pins into two tracks that run under the chip, with C10 across them.
- **J60 has +5V at the top and GND at the bottom.** FS1, REV and FWD fan straight to U4. +5V and +3V3 leave J60 on its edge side and run down the left edge; SDA and SCL come down beside J65; all four turn right into U1 and PS1 in the order those parts need.
- **Logic ground for the lower parts** runs from the top of U4 over the top of J60 and down the left edge, outside +5V and +3V3. It is a long way round, about 80 mm, for a few milliamps.
- **Parts used as bridges:** +5V passes between C4's pads, SDA between R3's and ISO_5V between R4's.
- **A0** is tied to the breakout's GND pin by a track under its row of pins.
- **Each net is one tree.** A branch joins the copper its net already has at the nearest point (`~` in `tools/route_order.txt`), so no two tracks of the same net run side by side.
- **Corners are rounded** (Zeke's preference). Where two tracks of a net meet at an angle the corner is an arc, 1.5 mm radius where there is room and smaller where the legs are short. A corner stays sharp if even a 0.3 mm arc would come within clearance of another net or leave its zone. `CORNER_R` sets the radius.
- **The breakout must overhang upward,** toward U4. Below its row of pins are U2 and C3, which stand taller than a header.

### Wire links

Four, drawn on F.Cu in KiCad and red in `docs/board.svg`; two of them only if CAN is fitted. Each is a straight preformed breadboard jumper on the plain side, soldered into two 0.9 mm holes with 2 mm pads. Coordinates are mm from the board's top-left corner, seen from the plain side.

| Net | From | To | Wire | Why |
|---|---|---|---|---|
| GND | 12.4, 35.4 | 17.4, 36.8 | 2-pitch (5.1 mm) | J60's GND pin, over SCL and SDA, to the GND track beside J65 |
| ISO_GND | 53.4, 26.2 | 53.4, 38.8 | 5-pitch (12.7 mm) | The REV and FWD contact returns (U5 pin 8, U6 pin 5) to B1−. **Flawed: its upper hole is inside U6 pin 5's pad, under the lead. See below** |
| +3V3 | 16.8, 46.6 | 15.4, 51.6 | 2-pitch (5.1 mm) | Only for CAN: +3V3 over +5V and GND to U3, R7 and C7 |
| ISO_5V | 35.0, 55.2 | 30.2, 61.2 | 3-pitch (7.6 mm) | Only for CAN: isolated 5 V to U3 |

**Flaw in the ISO_GND link, found 3 December 2026 on the built board.** Its upper hole (53.4, 26.2) sits in the middle of U6 pin 5's surface-mount pad (53.5, 26.4), so with U6 soldered the lead covers the hole and the wire cannot be soldered there. The copper it has to reach is a small island: U5 pin 8 (REV return), U6 pin 5 (FWD return) and the 2.5 mm of track between them. Without the link, FWD and REV close onto nothing.

*Fix on the rev B board as built:* leave the top-side jumper out and fit the link on the copper side. Solder about 20 mm of thin insulated wire (30 AWG wire-wrap wire) from the lower link pad (53.4, 38.8) to U6 pin 5's lead, or to the bare track between U6 pin 5 and U5 pin 8. Run it outboard of U6, between U6's pins 5 to 8 and J63/J66: it crosses FWD_A, SPARE_B and SPARE_A, which is why it must be insulated. Keep it off U6's body side, which is the isolation gap. Check: U5 pin 8 and U6 pin 5 read under 1 Ω to ISO_GND (J64 pin 2), and ISO_GND still reads open to GND (J60 pin 1).

*Fix for the next revision:* no link hole inside or touching a surface-mount pad. Give the island its own 2 mm link pad clear of U6, and add a check to `tools/make_pcb.py` that fails the build when a link hole lands within 1 mm of a surface-mount pad. The other three links are clear of pads on this board, though the +3V3 link's upper pad (16.8, 46.6) overlaps C4 pin 1's pad by 0.15 mm; that link is CAN-only and is not fitted.

The ISO_GND link exists because B1− is kept off J63, so that no short between neighbouring J63 pins can look like a direction command. Zeke chose to keep it (2 December 2026).

### Files for the mill and the bench

| File | What |
|---|---|
| `fab/` | Bottom copper and outline Gerbers, Excellon drill (`.xln` and `.txt`) for Bantam |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Assembly drawings; the bottom one is mirrored, as seen from the copper side |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Placement sheets for soldering each side, with the wire links |
| `docs/board-bottom-labeled.svg` | The copper side with every track, part and pin named, for probing |
| `docs/board.svg` | Both sides overlaid, top view |

## Connectors

Molex SL vertical headers, 2.54 mm pitch (70543 series), as on M1 and M2. Nothing on this board carries more than a few tens of mA. Pin 1 is the square pad. Sizes are the ones Zeke owns in quantity: 2, 5 and 8 pin.

**J60, from M1 J11** (8 pin, left edge, pin 1 at the bottom)

| J60 | Net | M1 J11 pin |
|---|---|---|
| 1 | GND | 1 |
| 2 | SDA | 2 |
| 3 | SCL | 3 |
| 4 | FWD | 4 |
| 5 | REV | 5 |
| 6 | FS1 | 6 |
| 7 | +3V3 | 7 |
| 8 | +5V | 8 |

The cable is one to one. M1's J11 is two 4-pin headers in line, so the M1 end takes two 4-pin housings and this end one 8-pin housing.

**J61, from M1 J14** (2 pin, CAN, not used: see the note at the top; lower left beside U3): 1 SEV_CAN_RX, 2 SEV_CAN_TX.

**J62, from M2 J41** (2 pin, top edge above U4, straight cable): 1 +5V_SAFE, 2 GND.

**J65, spare command** (0.1 in header, optional): 1 SPARE_IN, 2 GND.

**J63, Sevcon switches** (5 pin, right edge beside U5 and U6; battery potential)

| J63 | Net | To |
|---|---|---|
| 1 | FS1_A | Sevcon pin 3 |
| 2 | FS1_RTN | e-stop pole 1, then B1− |
| 3 | REV_A | Sevcon pin 11 |
| 4 | not connected | |
| 5 | FWD_A | Sevcon pin 18 |

**J66, spare contact** (2 pin, optional, right edge below J63; battery potential): 1 SPARE_A, 2 SPARE_B.

**J64, Sevcon throttle and CAN** (5 pin, right edge, lower half; battery potential)

| J64 | Net | To |
|---|---|---|
| 1 | THROTTLE | Sevcon pin 19 |
| 2 | ISO_GND | B1− |
| 3 | ISO_GND | B1− (second wire, or spare) |
| 4 | SEV_CANL | Leave unwired (was Sevcon pin 15; see the note at the top) |
| 5 | SEV_CANH | Leave unwired (was Sevcon pin 8; see the note at the top) |

Sevcon pin 23 is not CAN Low; it is the termination link. Jumper 23 to 15 to switch in the Sevcon's internal 120 Ω when it is an end of the bus.

`M3_CONN=wago` or `M3_CONN=microfit` before `tools/build.sh --sch` swaps the connector family in the schematic. The board placement is written for SL.

## PhotoMOS and U4 pin assignment

Chosen for the board: seen from the plain side, a copper-side DIP-8 runs pin 4 to pin 1 down its logic edge and pin 5 to pin 8 down its battery edge. A PhotoMOS contact has no polarity, so either contact pin can be the Sevcon side.

| Channel | U4 in / out | PhotoMOS | LED pins (A, K) | Contact pins |
|---|---|---|---|---|
| FS1 | 1 / 16 | U5, second half | 3, 4 | 5 FS1_A, 6 FS1_RTN |
| REV | 3 / 14 | U5, first half | 1, 2 | 7 REV_A, 8 B1− |
| FWD | 5 / 12 | U6, second half | 3, 4 | 6 FWD_A, 5 B1− |
| SPARE | 7 / 10 | U6, first half | 1, 2 | 8 SPARE_A, 7 SPARE_B |

## Footprints

| Part | Footprint |
|---|---|
| U4 ULN2003A | DIP-16, pads enlarged for the milled board; fits the chip or a socket |
| U5, U6 AQW210EHA | `m3_oneboard:Panasonic_AQW21xEHA_SMD`, copied from the PhotoMOS board, courtyard trimmed so two sit end to end |
| U1 ISO1540 | SOIC-8 |
| U3 ISO1050DUB | SOP-8, 2.54 mm pitch |
| U2 LP2950-5.0 | TO-92, leads spread to 2.54 mm |
| PS1 NME0509SC | SIP-4, 2.54 mm, from KiCad's Traco TME footprint (same pinout) |
| A1 MCP4725 breakout | Row of six holes, 2.54 mm: a socket strip, or the breakout's header pins soldered straight in |
| R, C | 1206 surface-mount, except C3 (radial electrolytic, 5 mm can, 2.0 mm leads) |
| D1 | 3 mm LED |
| JP1 | Two holes 2.54 mm apart for a header and shunt or a wire; a solder-jumper gap is too fine to mill |
| J60 to J64, J66 | Molex SL, pads enlarged |
| J65 | 1 × 2 pin header |

The through-hole footprints are written by `tools/make_fp.py` with the pad and drill sizes M1 and M2 use.

## Parts on hand

Checked against `control/orders/digikey-parts-owned.csv` on 2 December 2026. That file lists what was ordered from DigiKey, not what is left after M1 and M2 were built.

**Not in the DigiKey orders:**

- **MCP4725 breakout (A1).** Adafruit 935, or the one on the car.
- **ISO1050DUB (U3).** Not needed: do not fit (see the note at the top).
- **6-pin socket strip for A1 and a DIP-16 socket for U4.** Both optional: the breakout's pins and the chip can be soldered straight in.

**Bought, but check the count on the bench:**

- **2-pin SL headers:** 6 bought; M1 and M2 use four between them. This board needs one (J62), plus one each for J61 and J66 if CAN and the spare contact are fitted.
- **ULN2003AN (DIP):** 2 bought, one needed.
- **NME0509SC:** 3 bought, one needed. The schematic first named Mornsun's B0509S-1WR3, which was never ordered; the Murata part has the same SIP-4 pinout.

Everything else is in the orders with margin: AQW210EHA (10), ISO1540 (5), LP2950ACZ-5.0 (10), 10 µF 50 V radial (10), 100 nF and 4.7 µF 1206, every resistor value in 1206 (330, 470, 680, 4.7 k, 10 k, 100 k, 120), 3 mm green LEDs, 5-pin SL headers (28), 8-pin SL headers (3), SL housings and crimp terminals.

## Rules check

- **ERC:** KiCad 10.0.8, 0 errors, 0 warnings.
- **DRC:** with schematic parity, 0 violations, 0 unconnected, 0 parity issues.
- **`tools/check_nets.py`** reads the netlist and checks that every part has a footprint, no net has a single connection, every power input is driven, no two outputs share a net, and that with the five bridging parts removed no net joins the two zones. Result: PASS.
- **`tools/make_pcb.py`** checks every track, pad, wire link and link hole against its zone.

## Assumptions and unverified

- **The layout is machine-routed** from the order and waypoints in `tools/route_order.txt`. It passes DRC, but nobody has looked at it by eye in KiCad, and a hand pass could remove a link.
- **Footprints have not been checked against parts.** Print `docs/assembly-bottom.pdf` at 100 % and lay the parts on it before milling: the AQW footprint, the SIP-4 body of the NME0509SC, the 2.0 mm electrolytic and the enlarged pads.
- **NME0509SC pinout** is taken as 1 −Vin, 2 +Vin, 3 0 V, 4 +Vout on four pins in a row, the same as the B0509S. Check it against Murata's datasheet before soldering.
- **A1 pin order** is assumed to be Adafruit 935's (VDD, GND, SCL, SDA, A0, VOUT). **The SparkFun MCP4725 breakout does not fit this order** (found 3 December 2026): its header reads OUT, GND, SCL, SDA, VCC, GND. With OUT at the centre end, OUT and the first GND land on the right pads (VOUT and A0, which is tied to ISO_GND), but SCL and SDA are swapped and VCC and the second GND are swapped. Fit header pins for OUT and the first GND only, and cross the other two pairs with short insulated wires: SCL to the SCL pad, SDA to the SDA pad, VCC to the VDD pad at the J64 end, second GND to the GND pad or left off. Its I2C address is 0x60 (scanned 3 December 2026 through U1, with both crossovers fitted), not the Adafruit board's 0x62. Its EEPROM held the factory 2048, so it powered up at 2.5 V until 0 is written to the EEPROM (`E` in the bench sketch). The next revision should pick one breakout and say which. Check the breakout that's on the car, and that its board fits upward from its pins: there is about 14 mm from the row to the gap's turn, with nothing through-hole in the way.
- ~~+5V_SAFE under load.~~ Measured 3 December 2026: 4.74 V with three channels on, 8.7 mA per LED (see Bench test).
- **Indicator LEDs** from the PhotoMOS rev A board are dropped. The dashboard is meant to show state instead.
- **J63 and J64 pin orders are new on this board.** They follow the copper, and nothing is wired to them yet.
- Everything still listed under "Unverified" in `../drive-sevcon-m3-revA/README.md` (today's DAC supply, the MCP4725 address, Sevcon pin 19's input resistance, LP2950 heat with CAN) applies here too. CAN ground is settled: see the note at the top.

## Bench test

Traction power off throughout; J63 and J64 not connected to the car for steps 1 to 5.

`docs/m3_bench_test/m3_bench_test.ino` runs on M1's Teensy with J11 plugged into J60, and M1 powered from J1 (USB alone leaves +5V off). It scans for the DAC, writes throttle codes or volts, zeroes the DAC's EEPROM, toggles or walks FS1, REV and FWD, and makes M2's heartbeat. Without M1, a bare Teensy needs 4.7 k pull-ups from SDA and SCL to 3.3 V and 3.3 V on J60 pin 7; the wiring is at the top of the sketch.

For the first test on the real Sevcon use `docs/m3_sevcon_test/m3_sevcon_test.ino` instead, not this sketch: it closes one direction at a time, ends every run after 5 s, limits a run to 1.00 V of throttle, and stops on any key or when M2 drops out. Written 1 January 2027; tried in a desktop simulation only, not yet built with Teensyduino or run.

Results are in the Test log below.

1. **Isolation.** With nothing powered, measure J60 pin 1 (GND) to J64 pin 2 (ISO_GND): open circuit.
2. **Supply and throttle.** Run steps 1, 3 and 4 of the rev A bench test in `../drive-sevcon-m3-revA/README.md`, reading J60 for J50 and J64 for J51.
3. **Contacts.** Power J60, and J62 pin 1 at 5 V. Drive FS1, REV, FWD and SPARE high (3.3 V) one at a time. Each closes only its own contact: J63 pins 1 to 2 for FS1, J63 pin 3 to J64 pin 2 for REV, J63 pin 5 to J64 pin 2 for FWD, J66 pins 1 to 2 for SPARE. Measure the LED current (the drop across its 330 Ω) at 5 mA or more.
4. **Supply off.** Remove the 5 V from J62 with every command still high. Every contact must read open, and J62 pin 1 must read 0 V.
5. **With M2.** Connect M2's J41 in place of the bench supply. Contacts close only with the loop closed and the heartbeat running; press and release the e-stop with the Teensy holding commands high, and M2 must re-enable without a fault.

## Test log

Newest first. A result without a reading was reported as a pass and not written down at the time.

**3 December 2026, on M1, then with M2.**

- D1 lit; A1's VDD against J64 pin 2 (ISO_GND) read 5 V.
- First scan found nothing, with SDA held low. The cause was on M1, not here: a solder bridge from a GND link pad to SDA (`../drive-core-m1/README.md`, wire links). With that cleared, the scan found the MCP4725 at 0x60, output 2048, EEPROM 2048.
- Contacts: FS1 closes on its command. REV and FWD each read 25.2 Ω closed, measured at the relays (U5 pins 7 to 8, U6 pins 6 to 5) with the ULN2003A's outputs at 0.7 V. The meter's leads read 0.3 Ω shorted, so the contacts are about 25 Ω, the AQW210EHA's upper limit.
- REV and FWD first looked dead because they were metered against the FS1 return (J63 pin 2). They close to ISO_GND (J64 pin 2); J63 pin 2 connects to nothing but the FS1 contact until the car's e-stop wiring takes it to B1−.
- Passed, as reported by Zeke; the readings themselves were not written down: isolation (J60 pin 1 to J64 pin 2 open); REV and FWD at the connectors, each closing only on its own command; LED current (1.65 V or more across each 330 Ω); every contact open with the 5 V off J62; the DAC's EEPROM zeroed and the DAC waking at 0; throttle at 0, 2048 and 4095; throttle falling to 0 V with the 5 V removed.
- With M2 (the ATtiny board), same day, heartbeat from the sketch's `H` command, wire links on M2's e-stop connector (J9) and neutral connector (J7). Passed, as reported by Zeke, by LEDs, contact continuity and the sketch's SAFE_OK and NEUTRAL readout: contacts close only with the loop closed and the heartbeat running; e-stop link out opens them with a 3 s apply, link back re-enables with no fault; neutral opens them with no apply; stopping the heartbeat opens them and latches M2's fault LED until the e-stop link is cycled; commands high with no heartbeat close nothing.
  - The throttle output stays where it was (2.5 V before and after) when the e-stop link is pulled. The DAC runs from the isolated supply, not +5V_SAFE; the Sevcon is stopped by FS1 and the direction contacts opening.
  - Two things that cost time: uploading a sketch stops the heartbeat, so M2 comes back latched (steady red) and the e-stop link has to be cycled; and an earlier version of the sketch made the heartbeat in the main loop, which M2 rejected intermittently. The heartbeat now runs from a timer.
  - Measured with all three commands high: +5V_SAFE 4.74 V at J62 (pin 1 against pin 2), and 2.87 V across one 330 Ω resistor, which is 8.7 mA of LED current against Panasonic's 5 mA minimum. That leaves 1.87 V across the LED and the ULN2003A output together.
- Today's throttle voltages, measured at Byron's DAC output against B− at the battery pack on 3 December 2026: 0.50 V idle, 1.44 V on Triangle (`docs/vehicle-facts.md`). On this board with a 5.00 V supply those are DAC codes 410 and 1179; scale by the measured VDD. Still to do: reproduce both at J64 pin 1 on the car.

## Errata

The rev B board as built differs from the drawing in these ways. Each is described in full where it is linked.

- **ISO_GND link (L1) is on the copper side.** As drawn, its upper hole is inside U6 pin 5's pad. On the built board it is a short insulated wire from the lower link pad to U6 pin 5. See Board, Wire links.
- **The DAC breakout is SparkFun's, with two crossovers.** The pads are in Adafruit 935's order. SCL and SDA are crossed with wires, and so are VCC and the second GND. Its I2C address is 0x60. See Assumptions and unverified, A1 pin order.
- **U3 (ISO1050) is not fitted, and the CAN pins on J64 are not wired.** The Sevcon's CAN port is isolated from B−. See the note at the top and `docs/vehicle-facts.md`.
- **The +3V3 link's upper pad overlaps C4 pin 1's pad by 0.15 mm.** That link is for CAN only and is not fitted.

## Next rev

- Drop the CAN circuit: U3, C7, C8, R6, R7, JP1, J61, the CAN pins on J64, and the +3V3 and ISO_5V links that serve it.
- Drop the second B− pin on the Sevcon throttle connector (J64 pin 3). It is the same net as J64 pin 2 and nothing needs a second wire. With the CAN pins gone too, J64 becomes a 2-pin connector: THROTTLE and B− (Zeke, 5 December 2026).
- Drop the unconnected pin on the Sevcon switches connector (J63 pin 4). J63 becomes a 4-pin connector: FS1_A, FS1_RTN, REV_A, FWD_A, so a 4-conductor cable fills it with no empty position. B1− still stays off J63. REV and FWD become neighbours; accepted for a cable that is simpler to make (Zeke, 5 December 2026).
- Consider taking the Sevcon cable on one 23-way header on the board, in place of the Sevcon switches connector (J63) and Sevcon throttle connector (J64): a straight cable, plug to plug, from the Sevcon (Zeke, 5 December 2026; a generic 23-pin plug-and-header kit). The board would route FS1, REV, FWD and throttle in the battery zone and pass CAN High, CAN Low and CAN Ground (Sevcon pins 8, 15, 22) to a connector at logic potential for the CANable and M1. Open: the header's footprint and whether it mills single-sided (measure the part); pack voltage arrives on key switch (Sevcon pin 1) and the contactor pins (Sevcon pins 16 and 17) and has to leave the board again; B− and the FS1 return still need their own wires.
- Give the U5 pin 8 and U6 pin 5 island its own 2 mm link pad clear of U6.
- Add a check to `tools/make_pcb.py` that fails the build when a link hole is within 1 mm of a surface-mount pad or a link pad within 0.8 mm of another net's track.
- Pick one MCP4725 breakout and draw A1's pads in its order.

## Regenerating

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```

This rewrites the symbol library, footprints, schematic and board, runs ERC and DRC, and exports `fab/` and `docs/`. **It overwrites the schematic and the board**, so use it only until you start editing in KiCad. `tools/build.sh --sch` stops after the schematic.

- Part positions are in `tools/placement.py`; the routing order and the points each track passes through are in `tools/route_order.txt`.
- `tools/make_pcb.py` routes with `tools/router.c`, M1's grid router, which adds a wire link where a track can't get through.
- The schematic and symbol library are written in KiCad 7's format; the footprints and the board are KiCad 10 files.

## Files

| File | What |
|---|---|
| `drive-sevcon-m3-revB.kicad_pro` | Project file: open this one in KiCad. Holds the Othermill design rules |
| `drive-sevcon-m3-revB.kicad_sch`, `.kicad_pcb` | Schematic and board (generated) |
| `m3_oneboard.kicad_sym`, `m3_oneboard.pretty/` | Project symbols and footprints |
| `docs/`, `fab/` | Exports, reports and drawings listed above |
| `tools/` | Generators, placement, routing order and checks |
