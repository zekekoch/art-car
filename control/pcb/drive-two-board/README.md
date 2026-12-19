# Two-board drive controller: placement study

**Status: placement study, 19 December 2026. Not drawn (no schematic) and not laid out (no routing).** Zeke asked for a layout to look at and a parts order to have at home by about 29 December. The board files get drawn after M5 rev B's bring-up, and after the throttle input (Sevcon pin 19) has been measured.

The decisions behind this (two boards, Mini-Fit Jr., SOT-23 and SOD-123, filtered PWM throttle, latched IDC link) are in `../all-in-one-board-plan.md` and in the Decisions table on `project.html`.

| File | What it is |
|---|---|
| `docs/logic-placement.svg` (`.png`) | Logic board: M1 Core and M2 Safety, 121 x 76 mm |
| `docs/outputs-placement.svg` (`.png`) | Outputs board: M3 Sevcon, M4 Steering and M5 Brake, 121 x 97 mm |
| `docs/*-placement.json` | Every part: reference, value, footprint, position, rotation, side, and which board and reference it came from |
| `order-digikey.csv` | DigiKey upload: quantity, manufacturer part number, customer reference |
| `tools/` | `logic.py` and `outputs.py` write the drawings and the JSON (`python3 tools/logic.py`; needs KiCad's stock footprints at `KICAD_FOOTPRINT_DIR`, default `/usr/share/kicad/footprints`). `node tools/png.js <svg>` makes the PNGs. Plain Python: no pcbnew, so it runs on any KiCad version |

## How the placement was made

Each module keeps the arrangement it has on its built board, as one block, turned where its connectors need a different edge. That keeps every part next to the parts it was routed beside. Then:

- the connectors between modules are gone (M1's Safety, Sevcon, Steering, Brake and Brake power connectors, J10 to J15, and their partners on M2 to M5);
- the parts swapped for surface-mount ones sit where the old part's body was;
- references are renumbered by module so they stay traceable: M2's parts are 2xx on the Logic board, and M3's, M4's and M5's are 3xx, 4xx and 5xx on the Outputs board. "R507" is M5's R7.

The blocks still carry their old routing gaps, so both boards will shrink a little when they are routed. M4's block in particular was 9 % parts on its own board.

| Board | Outline | Parts' pad area | Share |
|---|---|---|---|
| Logic | 121 x 76 mm | 1,881 mm² | 20.5 % |
| Outputs | 121 x 97 mm | 2,130 mm² | 18.1 % |

A 4 x 5 in blank is 101.6 x 127 mm. Both fit. The Outputs board leaves only 2.3 mm a side across the 101.6 mm width, so measure what Bantam and the bracket need (`../four-boards-size-estimate.md` guessed 2 mm) before routing it at this size.

## Logic board (M1 and M2)

- M1's block is as built, less its module connectors, the power entry (moved to the Outputs board, below) and its corner holes on the right.
- M2's block is turned a quarter turn and sits at the right. Neutral switch (J207) is on the right edge and E-stop pole 2 (J209) on the top edge.
- Lights link (J8) moves to the right edge. Control box (J6) stays top left.
- To Outputs (J2), the 2 x 13 link, runs along the bottom edge. Its latches swing open past both ends, so nothing tall goes beside its ends.
- Four test pins along the bottom: GND (TP1), +5V (TP2), +3V3 (TP3), VM (TP4).
- Swapped: D4 (1N5817 to SS14), Q1 (MMBT3904), U3 (MCP1700T-3302E/TT), F1 (MF-MSMF050-2); M2's Q201 and Q202 (MMBT3904, MMBT3906) and F201 (MF-MSMF010-2).

## Outputs board (M3, M4 and M5)

- M3's block is turned a quarter turn, so Sevcon switches (J363), Spare contact (J366) and Sevcon throttle (J364) face the top edge. **The 4 mm isolation gap** is M3's gap carried over (the grey band), plus a new stretch to the right edge that takes in the throttle filter. Everything above and right of it is on the battery side.
- M4's block is turned so To CL86T (J403) and To angle pot (J404) face the bottom edge.
- M5's block is turned so To actuator pot (J534) faces the right edge. To actuator motor (J533) is now a 2-circuit Mini-Fit Jr. on the right edge.
- **Power in (J1)** is a 2 x 2 Mini-Fit Jr. at the top left, with M1's D1, D2 (MBR1045, still TO-220: they carry the brake current), D3 and C1 beside it. See the proposal below.
- To Logic (J2) runs down the left edge.
- Removed from M3: the MCP4725 socket (A1), the ISO1050 (U3) and its terminator (JP1, R6), the I2C pull-ups (R2, R3) and the CAN pins of the throttle connector, now 3 pins (J364: THROTTLE, ISO_GND, ISO_GND, as rev B's pins 1 to 3).
- Swapped: U304 (ULN2003ADR, SOIC-16, owned), C303 (10 µF 1206), F401 (MF-MSMF050-2), D501 and D502 (1N4148W, moved beside the driver), U301 (ISO7710FDR in the ISO1540's place).

### Throttle: filtered PWM (values are first guesses)

A Teensy PWM pin at about 36.6 kHz (12-bit) drives U301 (ISO7710FDR; side 1 on +3V3, side 2 on ISO_5V). Its F version holds its output low when the input or side 1's power is lost. On the battery side: R330 10 k and C330 0.01 µF, then R331 100 k and C331 0.001 µF, about 1.6 kHz per stage; U307 (MCP6002, on ISO_5V, C332 0.1 µF) buffers it, and R332 330 Ω feeds THROTTLE (J364 pin 1). U307's second half is wired as a follower with its input to ISO_GND. Today's 0.50 V idle and 1.44 V full throttle are 10 % and 29 % duty at 5.00 V. With the buffer, the Sevcon's input resistance only matters if it is under a few hundred ohms; measure it anyway (Sevcon pin 19 to B−, key off).

## Proposal, not yet decided: power in on the Outputs board

The plan file had a brake-supply cable from the Logic board to the Outputs board. This layout puts Power in (J1), the two OR-ing diodes and the bulk capacitor on the Outputs board instead, next to the brake driver, and sends VM to M1's 5 V converter (U2, TSR 1-2450) over two link conductors. The brake current then never crosses between the boards, there is one power connector instead of three, and the converter's few hundred milliamps at most are well inside two IDC conductors. Zeke to confirm.

## Link between the boards (J2 on each, 2 x 13, pin 1 to pin 1)

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | VM | 2 | VM |
| 3 | GND | 4 | +5V |
| 5 | +3V3 | 6 | FS1 |
| 7 | REV | 8 | FWD |
| 9 | +5V_SAFE | 10 | THROTTLE_PWM |
| 11 | GND | 12 | STEP |
| 13 | DIR | 14 | ENA |
| 15 | ALARM | 16 | INPOS |
| 17 | STEER_POT | 18 | +3V3_SENS |
| 19 | GND | 20 | BRAKE_POT |
| 21 | BRAKE_CS | 22 | BRAKE_PWM |
| 23 | BRAKE_DIR | 24 | BRAKE_FAULT |
| 25 | APPLY | 26 | NEUTRAL |

18 signals, 5 supply conductors and 3 grounds. The analogue lines (STEER_POT, BRAKE_POT, BRAKE_CS) sit beside a ground or a quiet supply. With the boards facing the same way, the ribbon runs straight; check the pin 1 ends when the boards are drawn.

## Parts order

`order-digikey.csv` holds what is not already owned, against `control/orders/digikey-parts-owned.md`: the throttle isolator and op-amp, the filter capacitors, the surface-mount swaps, Mini-Fit Jr. headers, housings, factory-crimped 16 AWG leads (Zeke, 18 December 2026) and loose 16 AWG pins and sockets in case he crimps his own, the IDC headers, sockets, strain reliefs and ribbon, and 3-pin SL headers and housings. Quantities follow `docs/bench.md`: five of anything over $1, 25 of cheap parts. Lines marked "check" have a part number not confirmed on DigiKey.

Owned and reused: everything else on the five boards, including the MBR1045s, ULN2003ADR, AQW210EHA, NME0509SC, LP2950, SN65HVD230, ATtiny84A-SSU, 74AHCT125, 74HCT157, TSR 1-2450, the 1206 resistors and capacitors, LEDs, the 470 µF capacitors, SL headers of 2, 4, 5 and 7 pins, and the Teensy socket strips. The Teensy 4.1 and the Pololu G2 are not DigiKey parts.

## Still to do

- Schematics for both boards, then routing; the placement here is a starting point for the generators.
- Confirm or drop the power-in proposal.
- Measure the throttle input's resistance (Sevcon pin 19 to B−, key off).
- Measure the Bantam margin, then decide whether the Outputs board stays 97 mm tall.
- Count connector lengths per edge (Sizing, step 1, `../CLAUDE.md`) once the schematic fixes each connector.
