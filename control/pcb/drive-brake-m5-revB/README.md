# Drive controller M5: Brake drive, rev B

**Status:** rev B laid out and milled 15 December 2026 (milled about 9 AM with a fresh 1/32" end mill in place of the old 1/32"; "sooo much cleaner" than before, Zeke). Not yet populated or tested. It replaces rev A (`../drive-brake-m5/`), whose traces were destroyed while desoldering the driver (Zeke, 15 December 2026). Zeke ran `tools/build.sh` on the Mac (KiCad 10) three times on 15 December 2026; the third is clean: ERC 0 errors, DRC with schematic parity 0 unconnected pads and no parity or clearance entries, `check_gaps.py --strict` 0 gaps, net check PASS. The first two found five mill gaps, a test pin too close to PGND and a placement fault in the generator, all fixed (see What has and has not been checked).

**What changed from rev A:** ten test pins (Test pins, below); no wire links, two 0 Ω 2512 resistors (JP1, JP2) carry NEUTRAL and the sense ground over other tracks instead; 1 k in series with BRAKE_PWM and BRAKE_DIR (R14, R15); the override LED (D3, R6) is back; the driver stands on socket strips; C1 is beside U1's supply pin; To actuator pot (J34) moved to the bottom edge; the board is 54 x 66 mm (rev A 60 x 63).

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
- **R14 and R15 (1 k) sit between From Core (J30 pins 4 and 5) and U1's inputs** (nets PWM_IN and DIR_IN). On rev A a reversed U1 put about 4.3 V straight onto two Teensy pins and killed the Teensy (rev A's Errata). With 1 k in the way that fault pushes about 1 mA into each pin, not a short's worth. The pull-downs stay on the connector side, so the divider with 10 k does not lower the Teensy's high level at U1 (U1's inputs draw no current).
- The mux runs from 5 V and reads the Teensy's 3.3 V as a valid high. The Pololu inputs accept up to 5.5 V.

Mux channels, chosen so the board routes on one copper side (11 December 2026). Select (pin 1) is OVERRIDE.

| Channel | Select low (Teensy) | Select high (override) | Output |
|---|---|---|---|
| 2 | BRAKE_PWM through R14 (PWM_IN, U1 pin 5) | OVERRIDE (U1 pin 6) | PWM_DRV (U1 pin 7) to the driver's PWM |
| 4 | BRAKE_DIR through R15 (DIR_IN, U1 pin 14) | NEUTRAL through JP1 (NEUTRAL_B, U1 pin 13) | DIR_DRV (U1 pin 12) to the driver's DIR |
| 1 | inputs on OVERRIDE (U1 pins 2, 3) | | unused (U1 pin 4 open) |
| 3 | inputs on GND (U1 pins 11, 10) | | unused (U1 pin 9 open) |

**Override LED (D3, yellow).** It lights while either override is active: OVERRIDE through R6 (1 k) to the LED and ground, about 2.5 mA, drawn from M2's APPLY or NEUTRAL output through D1 or D2. Whether M2's outputs hold a valid high with that load has not been measured (Unverified).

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
| To actuator pot (J34) | Molex SL 3 (70543-0002) | 1 +3V3_SENS, 2 POT_WIPER, 3 GND_S | PA-14P pot: high end, wiper, low end |

`tools/check_nets.py` checks the first three against M1's and M2's netlists pin by pin (`docs/net-check.txt`).

**Where it sits.** M5 goes to the right of M1. The left edge is as on rev A: From Core power (J32) at the top with PGND (J32 pin 2) the upper pole and VM (J32 pin 1) the lower, From Core (J30) below it with pin 1 (+5V) at the top, From Safety (J31) below that with pin 1 (APPLY) at the bottom. Meter the two power wires against M1's To Brake power (J15) before powering. To actuator motor (J33) is at the top right with BRAKE_M+ (J33 pin 1) the upper pole. **To actuator pot (J34) is now on the bottom edge**, right of centre, pins running left to right with +3V3_SENS (J34 pin 1) at the left; its cable leaves downwards. On rev A it was on the right edge.

**Three grounds.** The motor return (PGND) runs from From Core power (J32 pin 2) to C2 and the driver's two GND pins at its power end. Logic ground (GND) starts at the driver's logic GND pin and feeds the mux, the pull-downs and the LEDs. PGND and GND meet only inside the driver, so motor current does not flow in the logic ground tracks. The sense ground (GND_S) is the return of the pot (J34 pin 3), R12 and the two filter capacitors C3 and C4; it joins GND only through the sense ground jumper (JP2). It exists because those four parts are on the far side of the driver from the rest of the logic, and a 0 Ω part was the only way across without a wire link. From Core (J30) has no ground pin, as on M1; the logic return to M1 is through the driver and the 16 AWG ground wire.

## Test pins

Asked for by Zeke on 15 December 2026: with the cables plugged in, above all From Core (J30), rev A gave nowhere to clip a meter lead for +5V, ground or the motor supply. Each test pin is one 0.1 in header pin standing up from the top (plain) side, on a 2.0 mm pad with a 1.0 mm hole. The driver's own pins are tall and easy to reach, so its signals have no test pin.

| Test pin | Net | Where on the board (top view) | Use |
|---|---|---|---|
| GND (TP1) | GND | middle, left of the driver's bottom-left corner | meter black lead for every logic reading |
| +5V (TP2) | +5V | right of From Core (J30 pin 1) | supply to U1; source for the override jumper wire |
| +3V3_SENS (TP3) | +3V3_SENS | bottom, left of centre | sensor supply; pull-up of FAULT and SLP |
| BRAKE_POT (TP4) | BRAKE_POT | right of From Core (J30 pin 3) | pot reading as the Teensy sees it |
| APPLY (TP5) | APPLY | right of From Safety (J31 pin 1) | jumper to +5V (TP2) to extend with From Safety (J31) unplugged |
| NEUTRAL (TP6) | NEUTRAL | right of From Safety (J31 pin 2) | jumper to +5V (TP2) to retract |
| VM (TP7) | VM | right of From Core power (J32), lower | motor supply arriving |
| PGND (TP8) | PGND | right of From Core power (J32), upper | meter black lead for VM and the motor outputs |
| BRAKE_M+ (TP9) | BRAKE_M+ | left of To actuator motor (J33), upper | motor output |
| BRAKE_M− (TP10) | BRAKE_M− | left of To actuator motor (J33), lower | motor output |

- **Caps.** Zeke caps each pin with a single 1 x 1 jumper-wire housing when testing is done, so a stray wire cannot short one in service (15 December 2026). Each pin has a 2.6 mm square kept clear on the top side for it. Molex SL housings were turned down as too large and Keystone test loops were not on hand. Next to the apply diode (D1) the caps of APPLY (TP5) and NEUTRAL (TP6) clear the diode's glass by about 0.3 mm: seat D1 straight.
- The pins can be fitted later or left out; an empty hole changes nothing electrically.
- The four pins on the motor path (TP7 to TP10) are at VM: up to 24 V and, shorted, the full supply current. Cap them before the board goes in the car.
- VM (TP7) and PGND (TP8) are 3.4 mm apart, pads 1.4 mm apart. Clip one at a time or use the caps as guards.

## The Pololu driver on the board

- **On socket strips.** Rev A's driver was soldered in, and getting it out destroyed the board (Zeke, 15 December 2026). On rev B solder female header strips to the board and header pins to the driver, so it unplugs. It needs 17 positions: the 8-pin logic row, the 8-pin power row and one at VREF. The footprint is rev A's, unchanged. The motor current goes through the socket contacts, two per net. Header socket contacts are typically rated about 3 A each (not checked for the strips in the bins), against a current limit of about 5.6 A with R7 at 22 k; if the measured stall current calls for a higher limit, solder the power row in and socket only the logic row.
- Component side up, power end towards the top edge. Logic ground is the GND pin at the end of the logic row, beside DIR (Zeke, 11 December 2026); the GND hole beside VREF sits on the same copper and needs no pin. The driver's own 3V3 and VM logic pins land on pads that connect to nothing.
- **Pin order source.** Hole positions come from Pololu's drill guide `md31a-drill.dxf`; pin names from the bottom-silkscreen view in Pololu's dimension diagram of 3 March 2016, mirrored to the top view (`tools/pololu_g2.py`). Zeke's photos of his driver (11 December 2026, item 2992, underside marked md31c) show the same names in the same order, and the md31c part fitted rev A's holes (it was soldered into that board). Logic row from the board's right: VM, 3V3, CS, FLT, SLP, PWM, DIR, GND. Power row from the right: VIN, VIN, OUTA, OUTA, OUTB, OUTB, GND, GND.
- Nothing is under the driver on the top side. The surface-mount parts are on the copper side, some of them below it.
- By the footprint outlines the body of To actuator motor (J33) ends 1.2 mm above the driver's edge and 0.5 mm inside the board's right edge, and To actuator pot (J34) starts 5.5 mm below the driver. The driver's VM pin is the red pad in `docs/populate-top.svg`, at the bottom right. Lay the parts on `docs/assembly-top.pdf` printed at 100 % before soldering.

## Sizing

Height: the left edge is as on rev A, From Core power (J32) 15 mm, From Core (J30) 24 mm and From Safety (J31) 11 mm, 50 mm, plus the M3 screw heads at each end; the driver ends 52 mm down, and To actuator pot (J34) with R11 above it and R12 below takes the next 14 mm: 66 mm. Width: 13 mm for the headers and the test pins beside them, an 18 mm column for the pull-downs, the diodes, the LEDs and the mux, the driver's 20.8 mm and 2 mm to the right edge for the two lanes that run down to To actuator pot (J34): 54 mm. `docs/board-fill.txt`: parts cover 33 % of 54 x 66 mm (rev A: 28 % of 60 x 63).

Zeke asked for a narrower board (15 December 2026: "slightly egregious wasted space"). Rev B is 6 mm narrower and 3 mm taller, 6 % less area with 16 more parts. It was first routed at 52 x 65 mm; that left 26 pairs of pads under 1.5 mm apart, the worst 0.4 mm, so it went back out to 54 x 66. The 9 mm above the two WAGO connectors is still mostly the mounting holes' and the wire entry's; the holes could move down beside the connectors on a later revision.

Pads of different parts closer than 1.5 mm (`docs/board-fill.txt`), with the reason each stays:

- JP2 and U1 (0.5 mm): the nearest U1 pins are 8, which is GND like the jumper's pad, and 9, which connects to nothing.
- C1 and U1 (0.7 mm): the decoupling capacitor is against U1's supply pin on purpose; the close pads are the same two nets.
- R7 and the driver (0.9 mm), J31 and R3, J34 and R11, J34 and R12, JP1 and R8 (1.1 mm), J30 and R1 (1.2 mm): a 1206 beside the header pin it serves, as on rev A.
- C3 and C4 (1.1 mm), C3 and R10 (1.3 mm): the current-sense filter, moved right on 15 December 2026 to open the gap between R10 and PWM_DRV.
- R3 and NEUTRAL (TP6) (1.0 mm), D4 and R4 (1.0 mm), C1 and D2 (1.1 mm): the tightest joints between unrelated parts. Solder the 1206 first, then the through-hole part.
- The rest are 1.3 to 1.5 mm: R1 and BRAKE_POT (TP4), R14, R5 and R6 beside each other, D4 and R4 beside GND (TP1), D2 and R7, R11 and R13, VM (TP7) and PGND (TP8), C1, D3 and R6.

Solder the 1206 and 2512 parts and U1 first, then the diodes and LEDs, then the headers, sockets and test pins.

## Board

- Single-sided FR-1, 54 x 66 mm, copper on the bottom. 0.4 mm clearance and 0.4 mm signal tracks; the brake current path (VM, PGND, BRAKE_M+, BRAKE_M−) is 1.4 mm end to end. BRAKE_M+ runs round the right-hand end of To actuator motor (J33) to reach its upper pole.
- **No wire links.** Two 0 Ω 2512 resistors on the copper side do their job (Yageo RC2512JK-070RL, in the bins):

| Jumper | Joins | Tracks that pass between its pads |
|---|---|---|
| neutral jumper (JP1) | NEUTRAL from From Safety (J31 pin 2) to NEUTRAL_B (R4, D2's anode, U1 pin 13) | +3V3_SENS, BRAKE_FAULT, GND |
| sense ground jumper (JP2) | GND to GND_S | PWM_DRV, CS_RAW |

  Leave either one off and that net is open: without JP1 the neutral override does nothing, without JP2 the pot reads full scale and the current-sense filter floats.
- **Diodes as bridges.** D1 and D2 carry OVERRIDE over the tracks between the connectors and the mux. Form D1's leads 0.8 in (20.32 mm) apart and D2's 0.4 in (10.16 mm). Band (the − end) towards the top edge, in the square pad.
- **Resistors as bridges.** One 0.4 mm track passes between the pads of some 1206 parts, for example NEUTRAL between R3's and GND_S between R11's. `docs/board-bottom-labeled.svg` names every track.
- C1 (0.1 µF) is against U1's supply pin (U1 pin 16).
- Corners: a run of short jogs from the router's 0.2 mm grid is replaced by one straight track where clearance allows (`tools/make_pcb.py`, 15 pieces on this board), then corners are rounded as chains of straight tracks. No arcs: Bantam Tools 1.2.3 crashes on them.

## Files

| File | What |
|---|---|
| `fab/drive-brake-m5-revB-B_Cu.gbr`, `fab/drive-brake-m5-revB-Edge_Cuts.gbr` | Copper and outline for the mill |
| `fab/drive-brake-m5-revB.xln`, `fab/drive-brake-m5-revB.txt` | Drill file (Excellon, mm), the same data under both names |
| `docs/connector-labels.pdf` | Stick-on pin and name labels for the connectors, one strip of 1/2 in DYMO tape (`scripts/make_connector_labels.py --board m5b`). From Core (J30) gets one piece for each half; the two WAGO pieces are at 3.5 mm pitch; To actuator pot (J34) runs left to right, so its piece goes on turned a quarter turn. The test pins have no Dymo labels yet |
| `docs/driver-pinout.svg` | The Pololu driver's pins as fitted, top view, each with its net and where it goes (`tools/make_driver_pinout_svg.py`) |
| `docs/circuit.svg` | The circuit redrawn for reading (`tools/make_circuit_svg.py`, hand-placed; rev B's parts added by hand on 15 December 2026; checked by eye against the netlist, not by a tool). Yellow circles are the test pins |
| `docs/board-bottom-labeled.svg`, `docs/board-top-labeled.svg` | Each side with every track, part and connector pin named, for probing. Names and colours from `tools/bottom_labels.json` |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | What goes where, each side |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | 1:1 prints |
| `docs/board.svg` | Copper and parts |
| `docs/bom.csv`, `docs/netlist.net` | Parts and nets |
| `docs/drc-report.txt`, `docs/net-check.txt`, `docs/board-fill.txt` | Check outputs |
| `tools/placement.py`, `tools/route_order.txt` | Where the parts go and how the tracks run: change these, not the board |

Holes: 0.9 mm (diodes, LEDs, SL headers), 1.0 mm (driver sockets, test pins), 1.1 mm (C2), 1.2 mm (WAGO), 3.2 mm (mounting). 63 holes.

**Parts not in `control/orders/digikey-parts-owned.md`:** the Pololu driver (Zeke has it), the 3-pin SL header 70543-0002 (three used here; `docs/bench.md` says 3-pin SL is owned), and the 0.1 in header pins, socket strips and 1 x 1 jumper-wire housings for the test pins and the driver (Zeke: from stock, more header pins to be ordered, 15 December 2026).

## What has and has not been checked

**On the Mac, KiCad 10, `tools/build.sh` (Zeke, 15 December 2026), on the first rev B files:**

- ERC: 0 errors. The 21 warnings are all "configuration does not include the footprint library m5_brake".
- DRC with schematic parity: 0 unconnected pads, 0 footprint errors, no parity entries.
- `check_gaps.py --strict` listed five pad-to-track gaps of 0.79 to 1.10 mm: +3V3_SENS (TP3) and R15 and R11 to BRAKE_FAULT, C3 to VM, R10 to PWM_DRV. Fixed the same day: TP3 moved 0.6 mm down, BRAKE_FAULT dips 0.8 mm below R15 and turns up to the driver before it reaches R11, R10 and C3 moved 0.6 and 0.4 mm right and 0.1 mm up, R1 centred on the +5V track between its pads.
- That build also showed a fault in the generator: **KiCad 10 placed both WAGO connectors 5 mm from where KiCad 7 did**, under the motor-side test pins. The WAGO footprint has three pads to each number and `make_pcb.py` took whichever the KiCad version listed first. It now takes the pad nearest the footprint's anchor, so both versions give the layout drawn here. Rev A's generator has the same fault; rev A was only ever built on KiCad 7.

**In the cloud session after those fixes (KiCad 7.0.11):**

- `tools/check_nets.py`: PASS. 46 parts, 31 nets, every pin on its intended net, cables to M1 and M2 pin for pin.
- DRC by pcbnew's `WriteDRCReport` with the 0.4 mm rules: 0 clearance violations, 0 unconnected pads. Eight courtyard overlaps: From Core power (J32) with mounting hole H1 and From Safety (J31) with From Core (J30), both as on rev A; To actuator pot (J34) with mounting hole H4; U1 with C1 and with JP2 (Sizing); the override LED (D3) with the neutral diode (D2), bodies about 0.7 mm apart on the top; and the caps of APPLY (TP5) and NEUTRAL (TP6) with the apply diode (D1), 0.1 mm by the outlines, about 0.3 mm clear by the real parts.
- One tree per net (no loops), inside `tools/make_pcb.py`. No arcs in the copper file.
- A stand-in for `check_gaps.py` that reproduces what the Mac listed for TP3 and gives the same figures for the other four gaps: it lists none now. It cannot reproduce the real tool exactly, because KiCad's DRC reports one clearance entry per track.

**Second Mac build, same day, after those fixes:** ERC and parity unchanged, the WAGO connectors back at the board edges (eight courtyard overlaps, the same eight as the cloud build). `check_gaps.py` listed four more: R13 and R1 (twice) against tracks that pass between their own pads 0.70 mm from each, and BRAKE_M− (TP10) to PGND at 1.09 mm. The first three were the tool's fault, not the board's: KiCad's DRC reports one clearance entry per track segment unless asked for all, so the 0.70 mm gaps went unreported and the pads were listed for a wider gap further along the same track. `check_gaps.py` now passes `--all-track-errors`. TP10 moved 0.4 mm right. `check_nets.py` failed on the driver's two unused pins because KiCad 10 names their nets differently from the netlist `make_sch.py` writes; it accepts both names now.

**Third Mac build, 15 December 2026, 8:15 AM: all clean.** ERC 0 errors; DRC with parity 0 unconnected pads, 0 footprint errors, no clearance or parity entries, the same eight courtyard overlaps; `check_gaps.py --strict` 0 gaps; `check_nets.py` PASS. Zeke mills from that build's `fab/`. The files committed here are the cloud (KiCad 7) build of the same layout unless the Mac's outputs are committed over them.

**Fourth Mac build, 15 December 2026, 8:36 AM, with the square surface-mount pads: all clean.** ERC 0 errors (21 library warnings); DRC with parity 0 unconnected pads, 0 footprint errors, no clearance or parity entries, eight courtyard overlaps; `check_gaps.py` lists 0; `check_nets.py` PASS. New and expected: 24 `lib_footprint_mismatch` warnings, one per part whose pads were made rectangles.

The labeled board drawings use `paint-order` for their text halos (`control/pcb/tools/make_bottom_labeled.py`, all boards), which Illustrator ignores. Not fixed here.

## Bench test

The bring-up steps, with the expected reading at each point, are on the board's site page: [plan/control/m5-brake.html, Bring-up](../../../plan/control/m5-brake.html#bring-up). They are kept there and not here (Zeke, 11 December 2026: he wants them formatted). Record results below, in the Test log.

## Unverified

- **M2's APPLY and NEUTRAL outputs with the override LED's 2.5 mA on them**, as above. If the high level sags, raise R6.
- **Whether SLP needs R13.** A later reading in the bring-up thread was that the driver pulls SLP up itself; not confirmed here, so R13 stays.
- **R7 value**, as above.
- **Full retraction in neutral.** Whether running the actuator to its internal retract limit is safe for the brake linkage. If it is not, M2 must time the NEUTRAL signal the way it times APPLY.
- **12 V operation.** On the house battery alone VM is about 11.5 V. The driver works down to 6.5 V, but actuator force and speed at 12 V are unmeasured.
- **1.4 mm tracks at stall current.** M1's README gives about 30 °C rise at a continuous 5 A. Tin them or solder a wire along them if the measured stall current is higher.

## Test log

- **30 December 2026, step 6 begun (Teensy control, `m1_bench_test`), provisional.** M1 on 23.8 V at its 24 V input (first wired to the 12 V input by mistake), U4 removed. Report with BRAKE_PWM and BRAKE_DIR both on: SAFE_OK=1, NEUTRAL=1, ALARM=1, INPOS=1, BRAKE_FAULT=1, BRAKE_POT 0.02 V, BRAKE_CS 0.05 V. The brake first ignored the Teensy because the TP2 to NEUTRAL (TP6) jumper from 16 December was still on, holding the override. With the jumper moved to APPLY (TP5) the actuator moved; then, with the jumper removed, BRAKE_POT read about 0.17 V extended and about 0 V retracted. **These BRAKE_POT readings were taken with the pot miswired**: the wiper (green) was on GND_S and a pot end (white) on POT_WIPER (`docs/vehicle-facts.md`, brake actuator wires). Rewired with green on POT_WIPER (J34 pin 2), BRAKE_POT read 0.16 V retracted and 0.48 V extended, rising with extension, close to the 0.15 V and 0.47 V that the ohm readings predict with yellow on the grounded end. Which end wire is on J34 pin 1 is unconfirmed (`docs/vehicle-facts.md`). Still open: the stall current, and M2 driving APPLY and NEUTRAL. Not yet confirmed: that the Teensy alone drove each direction (Zeke, through the project chat).
- **30 December 2026, +3V3_SENS from M1.** With M1's new U3 (MCP1700-3302E/TO) fitted, +3V3_SENS (TP3) read 3.3 V with M5 connected to M1, in place of the 4.2 V it floated at on 16 December (Zeke, through the project chat). Step 5, the stall current, was not measured on 16 December: the Fluke 117 in series on its A jack read 0.000 A and the actuator did not move, so the meter's lead or fuse is suspect; the limit is still estimated from VREF, about 5.6 A. Step 6 (Teensy control with `m1_bench_test`) is next.
- **16 December 2026, steps 0 and 1 passed, as reported.** Step 2 first read +5V (TP2) to GND (TP1) as 2.2 V falling to 0: the step lacked a ground path with the driver out (now on the site page). Then M1 itself made no 5 V: a +5V short on M1, found and fixed (M1 README, Test log). M1's U3 is empty until parts arrive; step 2 resumes with the Teensy out.
- **16 December 2026, steps 2 to 4 passed** (Teensy out of M1; M1's U3 empty, so +3V3_SENS undriven). Step 2, driver out, GND (TP1) jumpered to PGND at From Core power (J32) plugged into M1: +5V 5 V; with +5V (TP2) on NEUTRAL (TP6) the override LED (D3) lit and PWM and DIR read 5 V; on APPLY (TP5) D3 lit, PWM (U1 pin 7) 5 V, DIR (U1 pin 12) 0 V. A first try with the jumper on the top pin of From Safety (J31) did nothing: that pin is GND (J31 pin 3), APPLY (J31 pin 1) is at the bottom. Step 3, driver in, jumper off: fault LED (D4) off, VM, +5V, VREF and BRAKE_M+ to BRAKE_M− as expected (as reported); +3V3_SENS (TP3) 4.2 V, lifted by the driver's own SLP pull-up with M1's U3 empty. Step 4 on the car's 24 V bus (23.6 V), pot unplugged so it could not load the undriven +3V3_SENS: with NEUTRAL high, PWM 5 V, DIR 5 V, SLP 4.82 V, BRAKE_M+ to BRAKE_M− 23.6 V; the actuator was already at its retract limit. APPLY extended it and NEUTRAL retracted it again, with the PA-14P's red wire on BRAKE_M+ (J33 pin 1): polarity correct as wired. Stall current (step 5) not yet measured.
- **15 December 2026, milled.** Zeke replaced the 1/32" end mill with a fresh 1/32" first and reported the board much cleaner than earlier ones. Nothing populated or powered yet.

Rev A's log, including the reversed U1 that killed M1's Teensy, is in `../drive-brake-m5/README.md`.

## Errata

- **Rev B's copper crashed Bantam Tools 1.2.3 on load; the cause was a rounded-rectangle surface-mount pad** (Zeke, 15 December 2026). The crash report ends in the same assert as on 11 December (`omc::CutManager::cut_arc`). The file had no arcs; the outline and drill files loaded. Zeke loaded seven test coppers. Crashed: square corners with raw stair-steps, straightened with square corners, rounded corners without straightening, pads only with no tracks, the full board with the 2512 pads' 0.249999 mm corner radius snapped to 0.25 mm, and pads only without the 2512 pads. Loaded: the full board with every rounded-rectangle pad (the 1206, 2512 and SOIC library footprints) made a plain rectangle. `tools/make_pcb.py` now does that to every such pad (`PAD_ROUND=1` brings them back). Which rounded pad trips Bantam was not found: rev A and M4 have rounded 1206 and SOIC pads and load. The zero-length draws removed earlier the same day were not the cause; they stay removed.

## Next rev

- Move the top mounting holes down beside the WAGO connectors and take up the 9 mm above them.
- Have the build fail when a power net has a narrow segment longer than a pad (carried from rev A).
- Dymo labels for the test pins.

## Regenerating

`tools/build.sh` rewrites the schematic, the board and every output from the scripts in `tools/`. It overwrites any edits made in KiCad.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```
