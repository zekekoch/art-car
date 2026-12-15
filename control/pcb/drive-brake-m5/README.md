# Drive controller M5: Brake drive

**Status:** superseded by rev B (`../drive-brake-m5-revB/`). This board was destroyed on 15 December 2026: the traces lifted while the driver was being desoldered (Zeke). Kept for its Test log and Errata. Rev A milled 11 December 2026 and populated; bring-up steps 0 to 2 passed 12 December 2026, stopped at step 3 when U1, fitted backwards, burned (Errata). Built in a cloud session on KiCad 7.0.11: net check passes, DRC shows 0 clearance violations and 0 unconnected pads. ERC, the schematic-parity DRC and `check_gaps.py --strict` have not run: they need KiCad 8 or later (see What has and has not been checked). Run `tools/build.sh` on the Mac before milling if there is time, and try the driver's header pins in the drilled holes before soldering it (the pin names are confirmed against photos of the part; the hole positions are from Pololu's md31a drill guide and the part is marked md31c).

Module 5 of 5 in `control/pcb/drive-board-wiring.md`. It drives the PA-14P brake actuator from a Pololu G2 High-Power Motor Driver 24v13 (item 2992, board md31a) and lets M2 Safety take the driver away from the Teensy in hardware.

## Until this board is built: a Cytron MDD20A straight from M1

Decision of 5 December 2026 (`project.html`). Not wired or tested yet. The MDD20A's figures are in `docs/bench.md`, Parts.

| M1 | To |
|---|---|
| BRAKE_PWM on M1's To Brake (J13 pin 4) | MDD20A PWM input of the channel used, with 10 k from that input to ground |
| BRAKE_DIR on M1's To Brake (J13 pin 5) | MDD20A DIR input of the same channel |
| VM and GND on M1's To Brake power (J15 pins 1 and 2), 16 AWG | MDD20A VB+ and VB−. Reversed polarity destroys the driver: meter it first |
| GND on M1's To Brake power (J15 pin 2) | MDD20A signal GND and the actuator pot's low end. To Brake (J13) has no ground pin |
| +3V3_SENS on M1's To Brake (J13 pin 7) | Actuator pot, high end. Never 5 V: the wiper goes to a Teensy pin |
| BRAKE_POT on M1's To Brake (J13 pin 3) | Actuator pot, wiper |

- BRAKE_CS (J13 pin 2) and BRAKE_FAULT (J13 pin 6) stay empty, and M2's To Brake (J42) stays unconnected.
- Missing against this board: the hardware apply and release from M2, a current limit the linkage can rely on (the MDD20A limits at about 60 A), fault and current sense. Keep the inline fuse.
- Polarity: keep "DIR low applies the brake". On the MDD20A, DIR low makes MxA positive, so the channel's MxA test button must extend the actuator; swap the motor wires if it retracts.

## Who drives the driver

A 74HCT157 mux (U1, SOIC-16) sits between the Teensy and the Pololu driver (U2).

| APPLY | NEUTRAL | Driver PWM | Driver DIR | Result |
|---|---|---|---|---|
| low | low | Teensy | Teensy | Normal closed-loop braking |
| high | low | held on | low | Extend at the current limit (brake on) |
| any | high | held on | high | Retract to the actuator's internal limit switch (brake off) |

- APPLY and NEUTRAL arrive from M2 on From Safety (J31) as 5 V signals. D1 and D2 OR them into OVERRIDE, the mux's select. Each has a 10 k pull-down (R3, R4; R5 on OVERRIDE), so with From Safety (J31) unwired the Teensy always has control. That is how M5 gets tested before M2 is connected.
- BRAKE_PWM and BRAKE_DIR have 10 k pull-downs (R1, R2), so a resetting Teensy commands no drive. The Pololu driver brakes the motor (both outputs low) whenever PWM is low.
- The mux runs from 5 V and reads the Teensy's 3.3 V as a valid high. The Pololu inputs accept up to 5.5 V.

Mux channels, chosen so the board routes on one copper side (11 December 2026). Select (pin 1) is OVERRIDE.

| Channel | Select low (Teensy) | Select high (override) | Output |
|---|---|---|---|
| 2 | BRAKE_PWM (U1 pin 5) | OVERRIDE (U1 pin 6) | PWM_DRV (U1 pin 7) to the driver's PWM |
| 4 | BRAKE_DIR (U1 pin 14) | NEUTRAL (U1 pin 13) | DIR_DRV (U1 pin 12) to the driver's DIR |
| 1 | inputs on OVERRIDE (U1 pins 2, 3) | | unused (U1 pin 4 open) |
| 3 | inputs on GND (U1 pins 11, 10) | | unused (U1 pin 9 open) |

**No override LED on rev A.** The November schematic had a yellow LED (D3, with R6) that lit while either override was active. It is left off this board: there was no place for it outside the driver's outline with a ground nearby that did not cost another wire link. M2's apply LED (D4 on M2) shows the apply pulse, and OVERRIDE can be metered at the banded (−) end of D1 or D2. Next rev puts it back.

## Actuator polarity is fixed by the hardware override

DIR high makes the driver's OUTA positive, and OUTA is BRAKE_M+ on To actuator motor (J33 pin 1). NEUTRAL drives DIR high, so **BRAKE_M+ on To actuator motor (J33 pin 1) positive must retract the actuator (brake off)**. If the first bench test extends it instead, swap the two motor wires at To actuator motor (J33). Firmware follows the same convention: DIR low applies.

## Current limit (R7)

A resistor from the driver's VREF to ground lowers its limit from the 30 A default. Pololu gives one point: 100 k is about 16 A, and says the threshold is imprecise at low settings.

R7 is 22 k, estimated at about 5 A by extrapolating. It is a placeholder:

1. Measure the PA-14P stall current at 24 V and at 12 V (open item in the wiring doc).
2. Pick a limit above normal running current and below what the linkage tolerates.
3. Fit R7, then measure VREF with a meter. Limit in amps = (VREF − 0.05 V) / 0.04.

The same limit applies in all three modes, including the hardware apply.

## Sleep, fault and current sense

- **SLP:** R13 (1 k) pulls the driver's SLP pin up to +3V3_SENS. Pololu's dimension drawing for md31a shows SLP pulled low on the board, so left open the driver would stay asleep; the November schematic left it open.
- **Fault:** the driver's FLT output is open-drain. R8 pulls it up to +3V3_SENS, so BRAKE_FAULT is low on a fault. The fault LED (D4, red, with R9) lights at the same time. Faults are not latched in the driver.
- **Current sense:** 40 mV/A plus about 50 mV offset, so 5 A reads 0.25 V. The reading is zero while PWM is low and while the driver is current-limiting, so firmware must sample during the on-time. Pololu says not to put a capacitor directly on CS; R10 (10 k) sits between the pin and C3 (0.1 µF).
- **Position pot:** same input as the steering pot on M4: R11 (1 k) and C4 (0.1 µF). R12 (1 M) pulls a broken wiper wire to 0 V.

## Connectors

Pin 1 is the square pad. Pin numbers of the split header run straight through both halves, as on M1.

| Connector | Part | Pins, in order | Goes to |
|---|---|---|---|
| From Core power (J32) | WAGO 2601-1102 | 1 VM, 2 PGND | M1's To Brake power (J15), same order, 16 AWG |
| From Core (J30) | Molex SL 4 + 3 (70543-0003 and 70543-0002) | 1 +5V, 2 BRAKE_CS, 3 BRAKE_POT, 4 BRAKE_PWM, 5 BRAKE_DIR, 6 BRAKE_FAULT, 7 +3V3_SENS | M1's To Brake (J13), same order and the same 4 + 3 split |
| From Safety (J31) | Molex SL 3 (70543-0002) | 1 APPLY, 2 NEUTRAL, 3 GND | M2's To Brake (J42), same order |
| To actuator motor (J33) | WAGO 2601-1102 | 1 BRAKE_M+, 2 BRAKE_M− | PA-14P motor, 16 AWG |
| To actuator pot (J34) | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 POT_WIPER, 3 GND | PA-14P pot: high end, wiper, low end |

`tools/check_nets.py` checks the first three against M1's and M2's netlists pin by pin (`docs/net-check.txt`).

**Where it sits.** M5 goes to the right of M1. From Core power (J32) and From Core (J30) are on M5's left edge, J32 above J30, as M1's To Brake power (J15) is above To Brake (J13) on M1's right edge; From Core (J30) runs pin 1 at the top. On From Core power (J32) the upper pole is PGND (J32 pin 2) and the lower is VM (J32 pin 1), read from the board file on 11 December 2026; an earlier version of this paragraph said pin 1 was at the top. Meter the two wires against M1's To Brake power (J15) before powering. From Safety (J31) is below them on the left edge with pin 1 (APPLY) at the bottom; check that cable's lie against M2 on the bench before cutting it. The motor wires and the pot cable both leave from the right edge: To actuator motor (J33) is at the top right with BRAKE_M+ (J33 pin 1) the upper pole, To actuator pot (J34) below it (Zeke, 11 December 2026; J33 first faced the top edge).

**Two grounds, joined in the driver.** The motor return (PGND) runs from From Core power (J32 pin 2) to C2 and the driver's two GND pins at its power end. Logic ground (GND) starts at the driver's two GND holes beside VREF and feeds everything else. They meet only inside the driver, so motor current does not flow in the logic ground tracks. From Core (J30) has no ground pin, as on M1; the logic return to M1 is through the driver and the 16 AWG ground wire.

## The Pololu driver on the board

- The driver stands on header pins, component side up, power end towards the top edge. It needs 17 pins: the 8-pin logic row, the 8-pin power row and one pin at VREF. Logic ground is the GND pin at the end of the logic row, beside DIR (Zeke, 11 December 2026); the GND hole beside VREF sits on the same copper and needs no pin. The driver's own 3V3 and VM logic pins land on pads that connect to nothing.
- **Pin order source.** Hole positions come from Pololu's drill guide `md31a-drill.dxf`; pin names from the bottom-silkscreen view in Pololu's dimension diagram of 3 March 2016, mirrored to the top view (`tools/pololu_g2.py`). Zeke supplied both on 10 December 2026. Zeke's photos of his driver (11 December 2026, item 2992, underside marked md31c) show the same names in the same order: VM, 3V3, CS, FLT, SLP, PWM, DIR, GND down the logic edge with VREF beside GND, and VIN, OUTA, OUTB, GND down the power edge, VM and VIN at the same end. The hole positions are still the md31a drill guide's, not measured on the md31c part: **before soldering, push the two header strips into the driver and try them in the drilled board.** Logic row from the board's right: VM, 3V3, CS, FLT, SLP, PWM, DIR, GND. Power row from the right: VIN, VIN, OUTA, OUTA, OUTB, OUTB, GND, GND.
- The surface-mount parts are on the copper side. Two wire links end under the driver, so **fit the three wire links before the driver**.
- By the footprint outlines the body of To actuator motor (J33) ends 1.8 mm above the driver's edge and 0.85 mm inside the board's right edge, and To actuator pot (J34) is 0.9 mm right of the driver. The driver's VM pin is the red pad in `docs/populate-top.svg`, at the bottom right. Lay the parts on `docs/assembly-top.pdf` printed at 100 % before soldering.

## Sizing

Left edge: From Core power (J32) 15 mm, From Core (J30) 24 mm and From Safety (J31) 11 mm make 50 mm, plus 7.3 mm at each end for the M3 screw heads: 64 mm, built as 63. Width: 7 mm of headers on the left, a 20 mm column for the pull-downs, the diodes and the mux, the driver's 20.3 mm, 7 mm for To actuator pot (J34) and edge margins: 60 mm. `docs/board-fill.txt`: parts cover 28 % of 60 x 63 mm.

The first outline was 52 mm wide. It grew to 60 mm for the three link holes and the two diodes' long leads, which no placement inside 52 mm left room for.

Pads of different parts closer than 1.5 mm (`docs/board-fill.txt`): D1–D2, D4–R9, J31–R3, J30–R1, J30–R8, R2–R8, R7–U2, R13–U2. All are in the column beside From Core (J30) or at the driver's pins, where the tracks leave the header 2.54 mm apart; none is under 0.9 mm. Solder the 1206 parts first, then the headers.

## Board

- Single-sided FR-1, 60 x 63 mm, copper on the bottom. 0.4 mm clearance and 0.4 mm signal tracks; the brake current path (VM, PGND, BRAKE_M+, BRAKE_M−) is 1.4 mm end to end. BRAKE_M+ runs round the right-hand end of To actuator motor (J33) to reach its upper pole.
- **Three wire links** (purple in `docs/populate-top.svg`; positions in mm from the top-left corner, seen from the top):

| Link | Net | From | To | Length |
|---|---|---|---|---|
| L1 | GND | 25.4, 38.2 | 42.6, 33.8 (under the driver) | 7 x 0.1 in |
| L2 | GND | 25.4, 38.2 | 28.0, 42.4 | 2 x 0.1 in |
| L3 | NEUTRAL | 22.4, 51.8 | 31.0, 42.4 (under the driver) | 5 x 0.1 in |

  The hole at 25.4, 38.2 takes two wires (1.3 mm drill). L3 passes 0.4 mm from the driver's VREF pad: use insulated wire for it.
- **Diodes as bridges.** D1 and D2 carry OVERRIDE over +5V, GND, BRAKE_DIR, BRAKE_FAULT and +3V3_SENS (D1 over NEUTRAL as well). Form D1's leads 0.7 in (17.78 mm) apart and D2's 0.6 in (15.24 mm). Band (the − end) towards the top edge, in the square pad.
- **Resistors as bridges.** One 0.4 mm track passes between the pads of each of these: +5V between R1's and R5's, NEUTRAL between R3's, BRAKE_POT between R10's and C3's, BRAKE_FAULT between R13's.
- C1 (0.1 µF) is about 6 mm from U1's supply pin, further than usual; the mux switches two slow signals.
- BRAKE_DIR passes between the two holes of link L2, under its wire, 1.0 mm from each hole's pad.

## Files

| File | What |
|---|---|
| `fab/drive-brake-m5-B_Cu.gbr`, `fab/drive-brake-m5-Edge_Cuts.gbr` | Copper and outline for the mill |
| `fab/drive-brake-m5.xln`, `fab/drive-brake-m5.txt` | Drill file (Excellon, mm), the same data under both names |
| `docs/connector-labels.pdf` | Stick-on pin and name labels for the connectors, one strip of 1/2 in DYMO tape (`scripts/make_connector_labels.py --board m5`). From Core (J30) gets one piece for each half; the two WAGO pieces are at 3.5 mm pitch |
| `docs/driver-pinout.svg` | The Pololu driver's pins as fitted, top view, each with its net and where it goes (`tools/make_driver_pinout_svg.py`) |
| `docs/circuit.svg` | The circuit redrawn for reading (`tools/make_circuit_svg.py`, hand-placed; checked by eye against the netlist on 11 December 2026, not by a tool) |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Each side with every track, part and connector pin named, for probing. Names and colours from `tools/bottom_labels.json` |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | What goes where, each side |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | 1:1 prints |
| `docs/board.svg` | Copper and parts |
| `docs/bom.csv`, `docs/netlist.net` | Parts and nets |
| `docs/drc-report.txt`, `docs/net-check.txt`, `docs/board-fill.txt` | Check outputs |
| `tools/placement.py`, `tools/route_order.txt` | Where the parts go and how the tracks run: change these, not the board |

Holes: 0.9 mm (links, diodes, LED, SL headers), 1.0 mm (driver pins), 1.1 mm (C2), 1.2 mm (WAGO), 1.3 mm (the two-wire link hole), 3.2 mm (mounting).

**Parts not in `control/orders/digikey-parts-owned.md`:** the Pololu driver (Zeke has it, 10 December 2026) and the 3-pin SL header 70543-0002 (three used here; `docs/bench.md` says 3-pin SL is owned).

## What has and has not been checked

Checked in the cloud session of 11 December 2026 (KiCad 7.0.11):

- `tools/check_nets.py`: PASS. 30 parts, 26 nets, every pin on its intended net, cables to M1 and M2 pin for pin.
- DRC by pcbnew's `WriteDRCReport` with the 0.4 mm rules: 0 clearance violations, 0 unconnected pads. The 44 entries left are 30 "library not configured", 10 silkscreen over copper, 1 silkscreen overlap and 3 courtyard overlaps (From Core power (J32) with mounting hole H1, From Safety (J31) with From Core (J30), R12 with R11).
- Bantam Tools 1.2.3 loads a copper file of this routing with square corners, and the board was milled from the files with corners as chains of straight tracks (Zeke, 11 December 2026).
- One tree per net (no loops) and the link-hole spacing, both inside `tools/make_pcb.py`.

Not checked, because KiCad 10 is not available in a cloud session:

- **ERC** and **schematic-parity DRC.** The schematic file is written in KiCad 10 format and KiCad 7 cannot open it. The board is built from the netlist `tools/make_sch.py` writes itself, so the two come from one description, but KiCad has not compared them.
- **`check_gaps.py --strict`** (hairline bridges from the 1/32" end mill). A stand-in using the same thresholds listed seven places; the tracks were moved and it now lists none. It is not the real tool: read `docs/gap-check.txt` after a Mac build, or look at Bantam's preview.
- `docs/schematic.pdf` and `docs/erc-report.txt` are not written by a KiCad 7 build. (The labeled board drawings were missing for the same reason until 11 December 2026; `control/pcb/tools/make_bottom_labeled.py` now runs on KiCad 7.) The November copies were deleted because they showed the old connectors.

`tools/build.sh` on the Mac runs all of it and rewrites the board from the same scripts.

## Bench test

The bring-up steps, with the expected reading at each point, are on the board's site page: [plan/control/m5-brake.html, Bring-up](../../../plan/control/m5-brake.html#bring-up). They are kept there and not here (Zeke, 11 December 2026: he wants them formatted). Record results below, in the Test log.

## Unverified

- **Pololu hole positions against the md31c part**, as above. The pin names are confirmed.
- **R7 value**, as above.
- **Full retraction in neutral.** Whether running the actuator to its internal retract limit is safe for the brake linkage. If it is not, M2 must time the NEUTRAL signal the way it times APPLY.
- **12 V operation.** On the house battery alone VM is about 11.5 V. The driver works down to 6.5 V, but actuator force and speed at 12 V are unmeasured.
- **1.4 mm tracks at stall current.** M1's README gives about 30 °C rise at a continuous 5 A. Tin them or solder a wire along them if the measured stall current is higher.

## Test log

**12 December 2026, bring-up steps 0 to 2** (Zeke, at the bench; driver soldered straight into the board, no header socket). Board milled from the files without arcs.

- Step 0 (labels, links, copper inspection) and step 1 (shorts, nothing connected): passed, as reported.
- Step 2, power from M1 on a 12 V bench supply: M1 to M4 draw 84 mA at 12 V; with M5's From Core power (J32) plugged in, 98 mA, so M5 idles at about 14 mA. With the supply's limit at 0.5 A it first sat at 5 to 6 V in current limit, most likely latched while C2 (470 µF) charged at power-on; at a 100 to 200 mA limit it came up at 12 V. Fault LED (D4) off; VM, +5V, +3V3_SENS, SLP and BRAKE_M+ to BRAKE_M− as expected, as reported.
- VREF read 1.211 V (about 29 A, the driver's default): R7 had been left off. With R7 (22 k) fitted, VREF 0.275 V, a limit of about 5.6 A by (VREF − 0.05 V) / 0.04. Not yet confirmed with the clamp meter (step 4).
- Step 3 at the car, M1 on the 24 V bus: with NEUTRAL jumpered high the actuator did not move either way round, and the fault LED (D4) flashed briefly each time, also with the motor unplugged. U1 turned out to be fitted backwards and burned; the Teensy on M1 died with it (Errata). Stopped here. The jumper was first taken from the driver's own 3V3 pin, whose neighbour is the driver's VM pin at 24 V: take it from +5V (J30 pin 1) or +3V3_SENS (J30 pin 7) instead.

## Errata

- **U1 (74HCT157) was fitted rotated 180° and burned; M1's Teensy 4.1 died with it** (12 December 2026). Its pin 1 went at the bottom left of the copper-side view instead of the top right, so its GND pin (8) sat on the +5V pad and its VCC pin (16) on GND. The mux outputs never followed NEUTRAL (DIR_DRV 0.09 V, PWM_DRV 0.12 V with NEUTRAL high), crept to about 1 V with nothing commanding them, then the chip popped and smoked with a hole near pins 13 and 14. The Teensy no longer responds on USB and has pits in its processor's moulding; the likely path is the reversed chip's protection diodes putting about 4.3 V from +5V onto BRAKE_PWM and BRAKE_DIR (Teensy pins 11 and 12), which are not 5 V tolerant. Fix: a new SN74HCT157DR, pin-1 dot at the top right as seen from the copper side, so its printing reads upside down from there. The populate drawings now show each IC's dot and notch, an enlarged view of U1 as seen from the copper side, a band on each diode and + / − at polarised leads, and the red pad now always marks the side the part itself is marked on, so it is the − lead (stripe) of C2 (`tools/make_assembly.py`). Before refitting a Teensy to M1, check M1's rails and To Brake (J13 pins 4 and 5) with no Teensy fitted, and power M5's new U1 on its own first.
- **The fab files merged at 08:05 on 11 December 2026 (commit 304cf3b) have a 0.4 mm neck in VM**, about 4 mm long, under the driver between the 1.4 mm trunk and the VIN pins (41.2 to 45.4 mm from the left edge, 25.2 mm down, top view). The router narrowed the track to pass C3's pad and nothing checked track width. Fixed in the files that followed by moving R10 and C3 down 0.2 mm; every segment of the four power nets is now 1.4 mm. A board milled from the first files needs a wire soldered along VM from the end of the wide trunk to the VIN pads before any motor current flows.
- **The fab files up to commit 7879704 crash Bantam Tools 1.2.3 on load** (Zeke, 11 December 2026): the copper file held 77 arcs, one for each rounded corner, and Bantam asserts in its arc cutting routine. Nothing was milled from them. The corners are now chains of straight tracks about 0.25 mm long, same radius; details in `docs/bench.md`, Mill.
- **Wire links L1 (GND) and L3 (NEUTRAL) each have one end under the driver (U2)** (Zeke, while populating, 11 December 2026). Neither connects to the driver. The driver has to stand on headers to clear them, and the links have to go in first; Zeke nearly soldered the driver before them. Fit L1, L2 and L3, then the driver on its header pins.
- **Some track corners milled rough** (Zeke, 11 December 2026): where a track steps sideways in several short jogs, or a rounded corner ends in a bump, the gap to the neighbouring track did not mill out smoothly. The jogs come from the router's 0.2 mm grid; the rounding step only handles a corner between two long legs.

## Next rev

- Put the override LED (D3, R6) back.
- Move C1 next to U1's supply pin.
- Take up the empty 6 to 7 mm at the top and bottom edges.
- Have the build fail when a power net has a narrow segment longer than a pad.
- Give links L1 and L2 a hole each, side by side, instead of the shared hole at 25.4, 38.2. Both wires fit in it (Zeke, 11 December 2026), but separate holes are much easier to solder.
- No wire-link end under the driver (U2) or any other part; the driver should not need headers for clearance.
- Straighten the short jogs in tracks before rounding corners, so every bend is one smooth corner.

## Regenerating

`tools/build.sh` rewrites the schematic, the board and every output from the scripts in `tools/`. It overwrites any edits made in KiCad.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```
