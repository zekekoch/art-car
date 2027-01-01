# Two-board drive controller: placement study

**The Logic board has since been laid out: `../drive-logic-revA/README.md` is right wherever this study differs** (Teensy pins, 0 Ω jumpers, no VM on the board, the ATtiny a DIP in a socket).

**The Outputs board has since been laid out: `../drive-outputs-revA/README.md` is right wherever this study differs** (104 x 75 mm, the converter added, the throttle in Sevcon signals (J363) and B− on its own connector (J364), Spare command (J365) on the bottom edge, C303 electrolytic).

**Status: placement study, 19 December 2026; connectors moved to the edges, steering (M4) moved to the Logic board and the link cut to 2 x 8 on 28 December 2026. Not drawn (no schematic) and not laid out (no routing).** Zeke asked for a layout to look at and a parts order to have at home by about 29 December. The board files get drawn after M5 rev B's bring-up, and after the throttle input (Sevcon pin 19) has been measured.

The decisions behind this (two boards, Mini-Fit Jr., SOT-23 and SOD-123, filtered PWM throttle, latched IDC link) are in `../all-in-one-board-plan.md` and in the Decisions table on `project.html`.

| File | What it is |
|---|---|
| `docs/logic-placement.svg` (`.png`) | Logic board: M1 Core, M2 Safety and M4 Steering, 115 x 75 mm |
| `docs/outputs-placement.svg` (`.png`) | Outputs board: M3 Sevcon and M5 Brake, 96 x 75 mm |
| `docs/*-placement.json` | Every part: reference, value, footprint, position, rotation, side, and which board and reference it came from |
| `order-digikey.csv` | DigiKey upload: quantity, manufacturer part number, customer reference |
| `tools/` | `logic.py` and `outputs.py` write the drawings and the JSON (`python3 tools/logic.py`; needs KiCad's stock footprints at `KICAD_FOOTPRINT_DIR`, default `/usr/share/kicad/footprints`). `node tools/png.js <svg>` makes the PNGs. Plain Python: no pcbnew, so it runs on any KiCad version |

## How the placement was made

Each module keeps the arrangement it has on its built board, as one block, turned where its connectors need a different edge. That keeps every part next to the parts it was routed beside. Then:

- the connectors between modules are gone (M1's Safety, Sevcon, Steering, Brake and Brake power connectors, J10 to J15, and their partners on M2 to M5);
- the parts swapped for surface-mount ones sit where the old part's body was;
- references are renumbered by module so they stay traceable: M2's and M4's parts are 2xx and 4xx on the Logic board, and M3's and M5's are 3xx and 5xx on the Outputs board. "R507" is M5's R7.

The blocks still carry their old routing gaps, so both boards will shrink a little when they are routed. M4's block in particular was 9 % parts on its own board.

| Board | Outline | Parts' pad area | Share |
|---|---|---|---|
| Logic | 115 x 75 mm | 2,139 mm² | 24.8 % |
| Outputs | 96 x 75 mm | 1,782 mm² | 24.8 % |

A 4 x 5 in blank is 101.6 x 127 mm. Both are 75 mm tall and fit with about 13 mm a side across the 101.6 mm width. The two link headers sit at the same height on their boards' facing edges, so with the boards side by side the cable runs straight (Zeke, 28 December 2026). Measure what Bantam and the bracket need (`../four-boards-size-estimate.md` guessed 2 mm) before routing at these sizes.

## Connector placement (Zeke, 28 December 2026)

Every cable connector sits on a board edge with its latch side facing out, so a housing's latch can be pressed from the edge. Seen from outside the board, pin 1 is then at the left end on every edge. The connectors are grouped by where their cables go:

| Board | Edge | Connectors |
|---|---|---|
| Logic | Top | Control box (J6), Lights link (J8), To angle pot (J16), To actuator pot (J17), E-stop pole 2 (J209), Neutral switch (J207) |
| Logic | Left | The Teensy's USB socket, with nothing tall in front of it |
| Logic | Bottom | To CL86T driver (J403), at the left end. It was on the left edge until it grew to ten pins (31 December 2026) |
| Logic | Right | To Outputs (J2) |
| Outputs | Right | Sevcon switches (J363), Spare contact (J366) and Sevcon throttle (J364), all on the battery side |
| Outputs | Top | Power in (J1) and To actuator motor (J533), the two Mini-Fit Jr. power connectors |
| Outputs | Left | To Logic (J2), Spare command (J365) |

The link is the one exception to "latch side out": the two J2 headers have the same orientation (pin 1 at the top, odd pins on the left), so with the Logic board to the left of the Outputs board a flat cable runs straight across without a twist.

## Logic board (M1, M2 and M4)

- M1's block is as built, less its module connectors, the power entry (moved to the Outputs board, below) and its corner holes on the right. M2's block is turned a quarter turn, sits at the right, and is closed up across the board to 84 % of its built spacing. AVR ISP (J243) is off the edge, beside the ATtiny it programs (Zeke, 28 December 2026): it is only plugged in to reflash.
- **M4 Steering, moved here on 28 December 2026 (Zeke's choice):** its parts are packed by hand in two rows under the Teensy (M4 rev A was only 9 % parts), with To CL86T driver (J403) on the left edge beside them, below the Teensy's USB socket (Zeke, 28 December 2026); since 31 December 2026 it has ten pins and is on the bottom edge. Its parts keep M4's numbers plus 400 (U401 is M4's U1). Its pull-ups and LEDs take the Teensy's +3V3 directly, as on M4 rev A, and its buffer U401 runs from +5V. The Logic board now holds everything at logic level; the Outputs board holds what touches the traction battery or motor current.
- **Both pot inputs:** To angle pot (J16, was M4's J4) and To actuator pot (J17, was M5's J34) are on the top edge with their filters (R16, R17, C16 from M4's R10, R11, C4; R18, R19, C17 from M5's R11, R12, C4), fed from the sensor 3.3 V (U3, between them). The actuator pot's low end goes to logic ground here, not to M5's sense ground.
- Lights link (J8) moves to the top edge, with its driver (Q1, R13, R14) beside it.
- To Outputs (J2), a plain 2 x 8 box header, sits on the right edge.
- Four test pins: GND (TP1), +5V (TP2), +3V3 (TP3), VM (TP4).
- Swapped: D4 (1N5817 to SS14), Q1 (MMBT3904), U3 (MCP1700T-3302E/TT), F1 (MF-MSMF050-2); M2's Q201 and Q202 (MMBT3904, MMBT3906) and F201 (MF-MSMF010-2); M4's F401 (MF-MSMF050-2).

## Outputs board (M3 and M5)

- **The split runs left to right** (Zeke, 28 December 2026): M3's block is as built, not turned, at the right, so its battery-side connectors are on the right edge. **The 4 mm isolation gap is straight**, top to bottom (the grey band): the two PhotoMOS relays (U305, U306) move onto the line of the isolator (U301) and its converter (PS301), which straddle it, with the ULN2003 and the LED resistors moved left with them. Everything right of the gap is the battery side, packed into one column with the throttle filter at its foot. The earlier versions turned M3 and ran the gap across the board, then used M3's stepped gap; both left battery-side board empty.
- M5's driver sits bottom left, with M5's small parts packed by hand in a row above it and a column to its right. **Power** is on the top edge, logic side: Power in (J1, 2 x 2 Mini-Fit Jr.) with M1's D1 and D2 (MBR1045, still TO-220: they carry the brake current), D3 and C1 beside it, and To actuator motor (J533, 2-circuit Mini-Fit Jr.).
- **Its own 3.3 V (U1, MCP1700T-3302E/TT, with C2 and C3, 1 µF):** made from +5V, so +3V3 does not cross the cable. It feeds U301's side 1 and M5's fault pull-up and LED (R508, R509) and sleep pull-up (R513), which took +3V3_SENS before. If it fails, U301 turns the throttle off (the F version's output goes low). TP503 is renamed 3V3.
- Removed from M3: the MCP4725 socket (A1), the ISO1050 (U3) and its terminator (JP1, R6), the I2C pull-ups (R2, R3) and the CAN pins of the throttle connector, now 3 pins (J364: THROTTLE, ISO_GND, ISO_GND, as rev B's pins 1 to 3). Removed from M5: the pot connector and filter (now on the Logic board) and its BRAKE_POT test pin.
- Swapped: U304 (ULN2003ADR, SOIC-16, owned), C303 (10 µF 1206), D501 and D502 (1N4148W), U301 (ISO7710FDR in the ISO1540's place).

### Throttle: filtered PWM (values are first guesses)

A Teensy PWM pin at about 36.6 kHz (12-bit) drives U301 (ISO7710FDR; side 1 on the Outputs board's 3.3 V from U1, side 2 on ISO_5V). Its F version holds its output low when the input or side 1's power is lost. On the battery side: R330 10 k and C330 0.01 µF, then R331 100 k and C331 0.001 µF, about 1.6 kHz per stage; U307 (MCP6002, on ISO_5V, C332 0.1 µF) buffers it, and R332 330 Ω feeds THROTTLE (J364 pin 1). U307's second half is wired as a follower with its input to ISO_GND. Today's 0.50 V idle and 1.44 V full throttle are 10 % and 29 % duty at 5.00 V. With the buffer, the Sevcon's input resistance only matters if it is under a few hundred ohms; measure it anyway (Sevcon pin 19 to B−, key off).

## Power in and the 5 V converter: on the Outputs board (Zeke, 28 December 2026)

Power in (J1), the two OR-ing diodes, the bulk capacitor and M1's 5 V converter (U2, TSR 1-2450) are on the Outputs board. The brake current never crosses between the boards, there is one power connector instead of three, and no 12 or 24 V reaches the Teensy's board. The Logic board gets +5V over the link, and a supply reading divided on the Outputs board.

## Link between the boards (J2 on each, 2 x 8, pin 1 to pin 1)

Cut from 26 to 16 conductors on 28 December 2026: the pots and M4 Steering moved to the Logic board and the Outputs board makes its own 3.3 V. The connector is a plain shrouded 2 x 8 box header (3M N2516-6002RB, about 28 x 9 mm) in place of the 2 x 13 with long latches (77 mm with the latches open), with a keyed IDC socket and strain relief on the cable.

The pin table is in the Outputs board's README, [To Logic (J2)](../drive-outputs-revA/README.md#to-logic-j2). Its order was settled between the two layouts and replaces the one first proposed here.

## Parts order

`order-digikey.csv` holds what is not already owned, against `control/orders/digikey-parts-owned.md`: the throttle isolator and op-amp, the filter capacitors, the surface-mount swaps, Mini-Fit Jr. headers, housings, factory-crimped 16 AWG leads (Zeke, 18 December 2026) and loose 16 AWG pins and sockets in case he crimps his own, the 2 x 8 box headers, IDC sockets, strain reliefs and 16-way ribbon, and 3-pin SL headers and housings. Quantities follow `docs/bench.md`: five of anything over $1, 25 of cheap parts. Lines marked "check" have a part number not confirmed on DigiKey.

Owned and reused: everything else on the five boards, including the MBR1045s, ULN2003ADR, AQW210EHA, NME0509SC, LP2950, SN65HVD230, ATtiny84A-SSU, 74AHCT125, 74HCT157, TSR 1-2450, the 1206 resistors and capacitors, LEDs, the 470 µF capacitors, SL headers of 2, 4, 5 and 7 pins, and the Teensy socket strips. The Teensy 4.1 and the Pololu G2 are not DigiKey parts.

## Still to do

- A clean `tools/build.sh` on the Mac for both boards (ERC, parity DRC, strict gap check).
- Measure the throttle input's resistance (Sevcon pin 19 to B−, key off).
- Measure the Bantam margin before routing (both boards leave about 13 mm a side on the blank, so this is no longer tight).
- Count connector lengths per edge (Sizing, step 1, `../CLAUDE.md`) once the schematic fixes each connector.
