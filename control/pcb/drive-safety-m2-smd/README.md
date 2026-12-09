# Drive controller M2 Safety, surface-mount layout

**Status:** routed, 5 December 2026; not ready to mill. ERC 0 errors, DRC 0 violations, 0 unconnected, 0 schematic parity issues (KiCad 10.0.8), but `docs/gap-check.txt` lists 15 pad-to-track gaps the 1/32" end mill would cut alone, and the build fails on that list until it is empty (Still to do). Not milled, not built.

The circuit is rev A's (`../drive-safety-m2-revA`): same parts, same references, same nets on every pin. `tools/check_nets.py` reads rev A's netlist and fails the build on any difference (`docs/net-check.txt`: 91 pins, all on rev A's nets). So the firmware in `../drive-safety-m2-revA/firmware` and the cables to M1, M3 and M5 carry over unchanged. For what the circuit does, the firmware and the pin table of U1, read rev A's README; this page covers the board only.

Rev A stays the board in use. This layout was drawn to see how small M2 gets with the surface-mount parts on hand (Zeke, 5 December 2026).

## What changed from rev A

| | Rev A | This layout |
|---|---|---|
| Size | 92 x 80 mm | 58 x 47 mm, 37 % of rev A's area |
| U1 | ATtiny84A-PU, DIP-14 in a socket | ATtiny84A-SSU, SOIC-14, on the copper side |
| Resistors, C3 | 1/4 W axial, disc | 1206, on the copper side |
| LEDs | 5 mm | 3 mm (Kingbright WP710A10, as on M4) |
| Q1, Q2, F1, connectors, programming header | through-hole | through-hole, the same parts |
| Wire links | 10, three of them hand-cut | 4, all straight kit jumpers |

Parts not in `control/orders/digikey-parts-owned.md`: the 2N3906 (Q2; rev A's came from elsewhere), the 3-pin SL header 70543-0002 (two needed; `docs/bench.md` says 3-pin SL is owned). Q1 and Q2 stay TO-92 because no SOT-23 transistors are on hand.

## Sizing

The sum the outline started from (`control/pcb/CLAUDE.md`, Sizing):

1. **Edges.** Right: From Core (J40), 5 pins, 15 mm. Bottom: To Brake (J42) and To Neutral (J7), 3 pins each, 20 mm, plus three LEDs. Top: To E-stop (J9), 7.5 mm. Left: To Sevcon Interface (J41), 7.5 mm. Each edge also loses 7.3 mm at both ends to the M3 screw heads.
2. **Area.** Pad areas add to 429 mm²; divided by 0.25 that is 1,716 mm².
3. **Overheads.** Four mounting holes, about 200 mm², and room for the links.

That gives about 50 x 42 mm. The first placement at that size left 13 connections unrouted. The board grew to 58 x 46 mm, and then to 47 mm tall so a link hole fits between U1 and the LED resistors. `docs/board-fill.txt`: parts on 16 % of the board, 21 % inside their own extent, one pad pair at 1.5 mm (R2 and R3).

## Board

58 x 47 mm, single-sided FR-1, copper on the bottom, M3 holes in the corners. U1, the 18 resistors and C3 sit on the copper side; everything else goes in from the plain side. Positions below are mm from the board's top-left corner, seen from the plain side.

- **Rules:** 0.4 mm clearance and 0.4 mm minimum track. GND and +5V are 0.8 mm where they have room.
- **From Core (J40)** runs down the right edge, SAFE_OK (J40 pin 1) at the top. Its body overhangs the board by 4.6 mm on the inboard side, which is why R4 sits 11 mm in from it.
- **Two tracks run behind From Core (J40),** between its pads and the board edge: LOOP_B from To Neutral (J7 pin 2) up to R1, R6 and To E-stop (J9 pin 1), and a ground track from GND (J40 pin 3) up to R1. Rev A carried LOOP_B on a 71 mm hand-cut wire.
- **+5V and RESET run side by side between U1's two pin rows** and out of its left end, to R14 and the programming header (J43).
- **Resistors as bridges:** NEUTRAL passes between the pads of F1, R18, R17 and R15 on its way to To Brake (J42 pin 2); LOOPB_IN between R5's pads; +5V_SAFE between R9's; MOSI between R14's; LOOP_LED between R2's.
- **LEDs:** fault (D5), heartbeat (D2) and apply (D4) along the bottom edge; loop (D1) and safe (D3) at the top left.

### Connectors

Pin orders are rev A's. Pin 1 is the square pad.

| Connector | Part | Pins, 1 first |
|---|---|---|
| From Core (J40) | Molex 70543-0004 | SAFE_OK, HEARTBEAT, GND, +5V, NEUTRAL |
| To E-stop (J9) | Molex 70543-0001 | LOOP_B, LOOP_C |
| To Neutral (J7) | Molex 70543-0002 | LOOP_A, LOOP_B, NEUTRAL |
| To Sevcon Interface (J41) | Molex 70543-0001 | +5V_SAFE, GND |
| To Brake (J42) | Molex 70543-0002 | APPLY, NEUTRAL, GND |
| Programmer (J43) | 2 x 3 pin header | MISO, +5V, SCK, MOSI, RESET, GND |

### Wire links

Four, fitted first from the plain side. Positions from the last build; `tools/make_pcb.py` prints them.

| Net | From | To | Jumper | Why |
|---|---|---|---|---|
| HEARTBEAT | 46.2, 19.2 | 29.2, 30.2 | 8 pitches, 20.3 mm | M1's pin order puts GND between HEARTBEAT and +5V; on the copper side U1's pins run the other way round |
| +5V_SAFE | 26.2, 9.4 | 38.6, 18.4 | 6 pitches, 15.2 mm | Over the loop inputs to R13 and SAFE_OK |
| RESET | 19.8, 24.8 | 16.4, 31.6 | 3 pitches, 7.6 mm | Over MOSI to RESET on the Programmer (J43 pin 5) |
| GND | 48.4, 12.2 | 46.8, 4.8 | 3 pitches, 7.6 mm | Over LOOP_B; joins the right-hand ground to the track along the top edge that feeds the left half |

The ground for the left and bottom of the board (LEDs, Q1, To Brake (J42), To Sevcon Interface (J41), the programming header) reaches the supply through that last link and one 0.8 mm track round the top and left edges. The currents are LED and logic currents, tens of mA.

## Files

| Path | What |
|---|---|
| `drive-safety-m2-smd.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | Project, schematic and board, written by the scripts |
| `m2_safety.pretty` | Milled-board footprints (`tools/make_fp.py`) |
| `fab/` | Bottom copper and outline Gerbers, drill file as `.xln` and `.txt` |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Placement sheets for each side |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Each side with tracks, parts and pins named |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Print at 100 %; the bottom one is mirrored, as the copper is seen |
| `docs/bom.csv`, `docs/netlist.net`, `docs/schematic.pdf` | Parts list, netlist, schematic |
| `docs/erc-report.txt`, `docs/drc-report.txt`, `docs/net-check.txt`, `docs/gap-check.txt`, `docs/board-fill.txt` | Check results |
| `tools/placement.py`, `tools/route_order.txt` | Part positions, and the order and waypoints the router follows. Edit these, then run `tools/build.sh` |

The scripts are M4 Steering's (`../drive-steering-m4/tools`). One addition: `ROUTER_DEBUG=1` makes `tools/router.c` say, for a connection it cannot make, how many places near each end would take a link hole.

## Still to do before milling

- **Empty `docs/gap-check.txt`.** 15 places where a track passes another net's pad at 0.80 to 1.09 mm. Each needs the track moved to 1.3 mm or more, by a waypoint in `tools/route_order.txt` or a part moved in `tools/placement.py`. The tightest: +5V_SAFE beside R9, LOOPB_IN beside R5, LOOP_LED beside R2.
- **Check the layout in Bantam's preview** for wings and bumps, as on M4.
- **Print `docs/assembly-top.pdf` at 100 %** and lay the through-hole parts on it. The courtyards clear in DRC, but D4 beside To Brake (J42) and D5 beside To Neutral (J7) are close.
- **HEARTBEAT's link is 20 mm of wire** on an edge-timed input. Rev A's was 7.6 mm. R4 (10 k to GND) is at the M1 end of it.
- The ERC report's two warnings are KiCad's library copies of the 2N3904 and 2N3906 symbols differing from the generated ones; rev A has the same two.

## Test log

Nothing yet: the board has not been milled.

## Errata

None: not built.

## Next rev

The redesign planned in rev A's README (ATtiny1614, one 74HCT08 on M3, serial status line, fewer LEDs) is unchanged by this layout. If it goes ahead, the single-pin UPDI header replaces the 2 x 3 programming header, which is what costs this board its RESET link and most of the room at the left end.
