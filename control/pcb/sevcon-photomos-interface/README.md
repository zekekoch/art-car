# Sevcon input interface (PhotoMOS), rev A

A small board that replaces the SunFounder 4-channel relay module switching the Sevcon Gen4's FWD, REV and FS1 inputs on the Loha Dragon base vehicle. Each input gets an isolated PhotoMOS contact instead of a 10 A hobby relay: nothing moves or wears at the Sevcon's ~1 mA, the Sevcon side has no polarity, and the inputs work from 3.3 V or 5 V logic, so the same board carries over from the Mega to an ESP32 or Teensy.

**Status:** designed and checked in KiCad 10.0.8, not yet built. ERC: 0 violations. DRC (all severities, with schematic parity): 0 violations, 0 unconnected items, 0 parity issues. The reports are in `docs/`.

## Files

| Path | What |
|---|---|
| `sevcon-photomos-interface.kicad_pro` | Open this in KiCad. Holds the Othermill design rules and net classes. |
| `.kicad_sch`, `.kicad_pcb` | Schematic and board |
| `sevcon_interface.kicad_sym`, `sevcon_interface.pretty/` | Project library: AQW210EHA symbol and footprint, Micro-Fit headers with enlarged pads |
| `fab/` | Bottom copper Gerber, board outline, drill file (Excellon, mm) for Bantam |
| `docs/schematic.pdf` | Schematic |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Assembly drawings at 2:1. The bottom one is drawn as seen from the copper side. |
| `docs/bottom-copper-1to1.pdf` | Copper at 1:1, as seen from the copper side, to print and lay parts on |
| `docs/board-bottom-labeled.svg` | The copper side seen from below, with every track, part and connector pin named and the chip pins listed, for probing. Made by `../tools/make_bottom_labeled.py` from the board and `tools/bottom_labels.json` |
| `docs/bom.csv` | Parts list |
| `tools/` | Python scripts that generated the project (see the end of this file) |

## Circuit, one channel

MCU pin → ULN2003A input → ULN2003A output pulls the PhotoMOS LED cathode low. The anode is fed from +5 V through 390 Ω. The PhotoMOS output is a dry contact between `x_A` and `x_B`. A 3 mm LED with 1 kΩ, also on the ULN2003A output, shows that the channel is commanded on.

- **Logic:** HIGH = contact closed. A floating or unpowered input reads as OFF, because the ULN2003A's internal input resistors pull it down. The Mega's pins float at reset, so a reboot reads as OFF. On an ESP32, avoid pins that are driven high or pulled up during boot (on the classic ESP32, GPIO 1, 3, 5, 14 and 15, for example).
- **Supply:** J1's supply pin must be 5 V even with a 3.3 V controller. From 3.3 V the PhotoMOS LEDs would get about 1.6 mA worst case, below the 3.0 mA they need to turn on. The command inputs themselves are fine at 3.3 V.
- **LED current:** (5.0 − 1.2 − 0.9) / 390 ≈ 7.4 mA typical, about 5.8 mA worst case (4.75 V supply, 1.5 V LED drop, 1.0 V ULN saturation). The AQW210EH needs 3.0 mA at most to turn on, and Panasonic recommends 5 to 30 mA.
- **Contact:** 25 Ω max on-resistance, 1 µA max leakage, 350 V rating. The Sevcon input sources about 1.3 mA through ~44 kΩ and switches below 4.4 V.
- **Supply load:** about 40 mA from the controller's 5 V with all four channels on.

**ULN2003A channels 2, 4 and 6 are deliberately unused,** with their inputs tied to GND and their outputs to +5 V. On a single-sided board the +5 V feeds to the PhotoMOS anodes would otherwise be trapped between the cathode traces. Routing +5 V through those unused output pads (joined by a trace under the chip) solves it. With the input grounded the output transistor is off, and its clamp diode sees 0 V, so nothing flows. This is why FWD, REV, FS1 and SPARE use ULN channels 1, 3, 5 and 7.

## Connectors

Both are Molex Micro-Fit 3.0, single row, vertical, through-hole, with positive latches.

**J1, logic (43650-0615, 6 pins).** Pin 1 is nearest the bottom edge. +5 V sits at the far end, next to the unused SPARE input, so a short or bad crimp beside it can't command FWD, REV or FS1. GND is next to FWD; a short there holds FWD off.

| J1 | Signal | Mega today |
|---|---|---|
| 1 | GND | GND |
| 2 | FWD | D6 |
| 3 | REV | D5 |
| 4 | FS1 | D4 |
| 5 | SPARE | free |
| 6 | +5 V | 5V |

**J2, Sevcon side (43650-0815, 8 pins).** One isolated contact pair per channel; run each pair to the Sevcon as a twisted pair, with every `_B` wire landing on B1−.

| J2 | Signal | To |
|---|---|---|
| 1 | FWD_A | Sevcon pin 18 |
| 2 | FWD_B | B1− |
| 3 | REV_A | Sevcon pin 11 |
| 4 | REV_B | B1− |
| 5 | FS1_A | Sevcon pin 3 |
| 6 | FS1_B | B1− |
| 7, 8 | SPARE_A, SPARE_B | spare contact pair |

The Sevcon pin numbers come from the commissioning checklist and the knowledge-transfer spreadsheet (2026-10-26). Check them against the installed 634F75601 connector before crimping.

## Firmware change: do this before plugging the board in

In `LohaDriveConfig.h`, change

```c
#define DIR_RELAY_ACTIVE_LOW     1   ->  0
#define FS1_RELAY_ACTIVE_LOW 1       ->  0
```

The relay module was active-LOW, so the firmware drives the pins HIGH to mean "off", including at startup. This board is active-HIGH. Without the change, FWD, REV and FS1 would all close together at power-up. Pin assignments (D6, D5, D4) don't change.

## Parts

| Qty | Ref | Part | MPN |
|---|---|---|---|
| 1 | U1 | Darlington array, SOIC-16 | TI ULN2003ADR |
| 2 | U2, U3 | PhotoMOS, 2 Form A, DIP-8 surface-mount terminal | Panasonic AQW210EHA |
| 4 | R1–R4 | 390 Ω 1206 | Yageo RC1206FR-07390RL |
| 4 | R5–R8 | 1 kΩ 1206 | Yageo RC1206FR-071KL |
| 4 | D1–D4 | 3 mm LED, any colour | |
| 1 | J1 | Micro-Fit 3.0 header, 6 pin vertical | Molex 43650-0615 |
| 1 | J2 | Micro-Fit 3.0 header, 8 pin vertical | Molex 43650-0815 |
| 1 + 1 | | Mating housings | Molex 43645-0600, 43645-0800 |
| 14 | | Crimp terminals | Molex 43030-0007 |
| 4 | | M3 standoffs, 6 mm or longer | |

## Milling and assembly (Othermill)

- **Board:** 80 × 48 mm, single-sided FR-1, copper on the bottom. Import `fab/*-B_Cu.gbl`, `fab/*-Edge_Cuts.gm1` and `fab/*.drl` into Bantam.
- **Check orientation before cutting.** This is a bottom-copper job, so compare Bantam's preview with `docs/assembly-bottom.pdf`, which is drawn from the copper side. U1's pin 1 and the J2 pin order are the easy things to check.
- **Clearances:** 0.4 mm everywhere on the logic side, so a 1/64" end mill fits through every gap, and 0.8 mm on the Sevcon side. Tracks are 0.4 mm, or 0.5 mm on the Sevcon side. The board rules floor is Bantam's 10 mil (0.254 mm) for the Othermill. The smallest hole is 0.9 mm.
- **Check the PhotoMOS footprint on paper first.** It starts from Panasonic's recommended mounting pad (1.5 × 1.9 mm, 2.54 mm pitch, 8.3 mm over the outer edges) and keeps its inner edge, but each pad is lengthened outward to 2.4 mm (9.3 mm over the outer edges) to leave margin at the lead toe and room for an iron. It hasn't been checked against a physical part. Print `docs/bottom-copper-1to1.pdf` at 100 % and set the AQW210EHA and both connectors on it.
- **Assembly:** U1, U2, U3 and R1–R8 go on the copper side. J1, J2 and the LEDs go in from the plain side and are soldered on the copper side. The holes aren't plated, so the connector pads are enlarged to 2.0 × 2.6 mm. Mount on standoffs of at least 6 mm, because the PhotoMOS stands about 3 mm proud on the underside.
- **Finish:** there's no solder mask, and only 1.0 mm of bare copper separates B1− from the next channel's input at J2 (for example REV_B next to FS1_A). Conformal-coat at least the Sevcon side against dust and moisture.
- **Harness:** the headers sit in unplated holes, so mating force and vibration load the pads. Tie the harness down close to the board.

## Layout notes

- The logic side and the Sevcon side meet only through U2 and U3. A 4 mm no-track keepout runs under both packages, following Panasonic's note not to route LED-side copper under the package (part of the output frame is exposed there). DRC enforces it.
- Logic copper is to the left of the dashed silkscreen line, Sevcon copper to the right.

## Before relying on it

- **Do:** bench-test with traction power off. Check each input closes only its own contact (meter across `x_A`/`x_B`) from both 3.3 V and 5 V. Check that all contacts are open at power-up and with J1 unplugged.
- **Know the failure mode:** a PhotoMOS usually fails shorted, where a relay usually fails open. A shorted FWD or FS1 channel is a drive request that stays on, and the Sevcon's own FS1 sequencing is then the only thing in the way. That's another reason the emergency stop must not depend on this board.
- **Defer:** isolating the throttle DAC. This board isolates FWD/REV/FS1, but the MCP4725's ground is still tied to B1−, so the controller ground and the pack negative remain connected.
- **Not included:** an emergency stop. That should stay independent of this board and of the controller (commissioning gate G04).

## Regenerating

The KiCad files are the source of truth now; edit them in KiCad. `tools/` holds the scripts that produced them: `make_lib.py` (project library), `make_sch.py` (schematic), `make_pcb.py` (placement and routing from the netlist), `set_rules.py` (design rules and net classes), and `build.sh` to run them all plus ERC/DRC. `build.sh` overwrites the schematic and board, so only use it to start over. It needs KiCad's own Python; see the top of `build.sh` for the macOS paths.
