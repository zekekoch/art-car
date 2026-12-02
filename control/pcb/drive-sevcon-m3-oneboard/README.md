# Drive controller M3: Sevcon, one board (rev B)

Rev B schematic, 2 December 2026. Not laid out, not built, not bench-tested.

This is the one-board M3 that Zeke and Claude agreed on 1 December 2026. It merges two rev A designs onto one board:

- `../sevcon-photomos-interface` rev A: the PhotoMOS contacts for FWD, REV and FS1.
- `../drive-sevcon-m3` rev A: the isolated throttle DAC and the optional isolated CAN transceiver.

On the new board a 74HCT08 replaces the PhotoMOS board's ULN2003, as in M2's next-rev plan (`../drive-safety-m2-attiny/README.md`, section 1). Both rev A folders are unchanged and still describe the boards that can be built today.

- Schematic: `drive-sevcon-m3-oneboard.kicad_sch`, PDF in `docs/schematic.pdf`, SVG in `docs/schematic.svg`
- Circuit redrawn for reading: `docs/circuit.svg`
- Netlist: `docs/netlist.net` (50 parts, 43 nets)
- Parts: `docs/bom.csv`
- Checks: `docs/net-check.txt` (see "Rules check" below; KiCad's ERC has not been run yet)

## Two zones

The board has one isolation gap, and both the contacts and the throttle straddle it.

| Zone | Ground | What is in it |
|---|---|---|
| Logic | GND, the Teensy's ground | U4 (74HCT08), the PhotoMOS LED sides, U1 side 1, PS1 input, U3 side 1, J60, J61, J62, J65 |
| Battery | ISO_GND = B1−, traction battery negative | The PhotoMOS contacts, U2, A1, U1 side 2, PS1 output, U3 side 2, J63, J64 |

Only U1 (ISO1540), U3 (ISO1050, optional), U5 and U6 (AQW210EHA) and PS1 (B0509S) cross the gap. `tools/check_nets.py` confirms this from the netlist: with those five parts taken out, no net in one zone connects to the other.

**Layout rule.** Make the gap well over 4 mm of bare board, with no copper in it and nothing routed under the bridging parts. A milled slot under U1 and U3 is worth considering. PS1's SIP-4 body puts its pins 2 (+Vin) and 3 (0V) only about 1 mm of copper apart; that is the part, not the layout, and it is the same on rev A.

## Circuit

The numbers match `docs/circuit.svg`.

1. **Gating.** U4 runs from LOOP_5V, which is M2's LOOP_C, after the neutral switch and e-stop pole 2. Each gate ANDs one Teensy command (FWD, REV, FS1, SPARE) with M2_OK. Opening either switch removes U4's supply, so every PhotoMOS LED goes dark with no chip involved.
   - Each command input has 10 k in series (R10 to R13) and 100 k to GND (R15 to R18), so a floating or unpowered Teensy pin reads as off.
   - M2_OK has one 10 k in series (R14) and is pulled down at the gate by R19 (100 k). A resetting or unprogrammed ATtiny, or a broken OK wire, reads as off.
2. **Contacts.** Each gate output drives its PhotoMOS LED through 390 Ω (R20 to R23). The contact closes the Sevcon input to B1−.
   - FWD and REV return to ISO_GND on the board.
   - FS1's return leaves on J63 pin 4, goes through e-stop pole 1 and then to B1−, as on rev A.
   - The SPARE channel is a floating contact pair on J63 pins 5 and 6. It is driven from the optional header J65.
3. **Isolated supply.** PS1 (Mornsun B0509S-1WR3) makes an isolated 9 V from M1's 5 V. R1 and D1 draw about 10 mA, its minimum load.
4. **Regulator.** U2 (LP2950-5.0) regulates that to 5.0 V (ISO_5V), the DAC's reference.
5. **I2C isolator.** U1 (ISO1540). Side 1 uses M1's pull-ups; R2 and R3 are the isolated side's.
6. **DAC.** A1 is an MCP4725 breakout on a 6-pin socket, A0 tied low.
7. **Throttle out.** R4 and C6 filter it. R5 holds THROTTLE at 0 V whenever the isolated side has no power.
8. **Optional CAN.** U3 (ISO1050) with C7, C8, R6, R7 and JP1. Leave them all off unless you want Sevcon telemetry on Teensy CAN3.

Stages 3 to 8 are rev A's throttle board, unchanged apart from reference names on the connectors.

### PhotoMOS LED current

Worked from datasheet figures only; measure it on the bench.

- **Worst case:** U4's output high is about 4.0 V at this load with LOOP_5V a little under 5 V, and the AQW210EHA LED drops up to 1.5 V. (4.0 − 1.5) / 390 Ω ≈ **6.4 mA**.
- **Typical:** about 4.6 V and 1.25 V, so ≈ **8.6 mA**.
- Panasonic's turn-on is 3.0 mA and its recommended minimum is 5 mA, so 390 Ω stays.
- Four channels on at once draw about 34 mA through U4's supply pin. The 74HCT08's limit is 50 mA, so there is margin, but not a lot. Don't add indicator LEDs to the gate outputs without recounting.

### Back-powering

With the loop open, U4 has no supply, but the Teensy and M2 still drive its inputs. Through the 10 k resistors, each high input can push at most about 0.3 to 0.45 mA into U4's protection diodes, about 1.3 mA if all five are high. Even if all of it reached one LED, that is under half the 3 mA a PhotoMOS needs to turn on. Bench test step 4 checks this for real.

## Connectors

**Connector style is open.** Zeke hasn't chosen between WAGO PCB lever terminals (screws loosen under vibration) and locking pluggable connectors (the board comes out without undoing every wire). The footprints are WAGO 2601 placeholders. To switch every connector at once:

```bash
M3_CONN=microfit tools/build.sh
```

That puts Molex Micro-Fit 3.0 vertical headers (43650 series) on J60 to J64. To try another family, add it to `FP_CONN` in `tools/make_sch.py`; it's one function. The pin order below doesn't change.

**J60, from M1 J11** (8 poles)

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

This follows M1 rev A's actual J11 order (`../drive-core-m1/README.md`), so a straight one-to-one cable works. The J50 table in `../drive-sevcon-m3/README.md` lists a different order; M1 rev A is what was built into the layout.

**J61, from M1 J14** (2 poles, optional CAN): 1 SEV_CAN_RX, 2 SEV_CAN_TX.

**J62, from M2** (3 poles; **next rev, assumed**)

| J62 | Net | M2 next rev |
|---|---|---|
| 1 | LOOP_5V | LOOP_C, after the neutral switch and e-stop pole 2 |
| 2 | M2_OK | ATtiny OK output, high = OK |
| 3 | GND | GND |

M2's next rev isn't drawn yet, so this pinout is a placeholder. Match it to M2 when M2 is drawn.

**J65, spare command** (0.1 in header, optional): 1 SPARE_IN, 2 GND.

**J63, Sevcon switches** (6 poles; battery potential)

| J63 | Net | To |
|---|---|---|
| 1 | FWD_A | Sevcon pin 18 |
| 2 | REV_A | Sevcon pin 11 |
| 3 | FS1_A | Sevcon pin 3 |
| 4 | FS1_RTN | e-stop pole 1, then B1− |
| 5 | SPARE_A | spare contact |
| 6 | SPARE_B | spare contact |

**J64, Sevcon throttle and CAN** (4 poles; battery potential)

| J64 | Net | To |
|---|---|---|
| 1 | THROTTLE | Sevcon pin 19 |
| 2 | ISO_GND | B1− |
| 3 | SEV_CANH | Sevcon pin 8 (optional) |
| 4 | SEV_CANL | Sevcon pin 15 (optional) |

Sevcon pin 23 is not CAN Low; it is the termination link. Jumper 23 to 15 to switch in the Sevcon's internal 120 Ω when it is an end of the bus.

The battery side is split so that B1− (J64 pin 2) never sits next to a switch input.

## Footprints

Every part has one, including PS1 and A1.

| Part | Footprint |
|---|---|
| U4 74HCT08 | SOIC-14 |
| U5, U6 AQW210EHA | `m3_oneboard:Panasonic_AQW21xEHA_SMD`, copied from the PhotoMOS board |
| U1 ISO1540 | SOIC-8 |
| U3 ISO1050DUB | SOP-8, 2.54 mm pitch |
| U2 LP2950-5.0 | TO-92 inline, wide |
| PS1 B0509S-1WR3 | Traco TME SIP-4 (same pitch and pinout) |
| A1 MCP4725 breakout | 1 × 6 pin socket, 2.54 mm |
| R, C | 1206, except C3 (radial electrolytic, 5 mm) |
| D1 | 3 mm LED |
| JP1 | 2-pad solder jumper, open |
| J60 to J64 | WAGO 2601 milled placeholders in `m3_oneboard.pretty`, see Connectors |
| J65 | 1 × 2 pin header |
| H1 to H4 | M3 mounting holes |

## Rules check

KiCad's ERC hasn't been run. This build machine has KiCad 7.0.11, whose `kicad-cli` has no ERC command. On a Mac with KiCad 8 or newer, `tools/build.sh` runs it and writes `docs/erc-report.txt`.

In its place, `tools/check_nets.py` reads the exported netlist and checks: every part has a footprint, no net has a single connection, every power input is driven, no two outputs share a net, and the isolation described above. Result: **PASS, 0 problems** (`docs/net-check.txt`).

## Assumptions and unverified

- **J62 pinout and the M2 signals.** LOOP_5V and M2_OK come from M2's next rev, which isn't drawn.
- **A1 pin order** is assumed to be Adafruit 935's (VDD, GND, SCL, SDA, A0, VOUT). Check the breakout that's on the car.
- **PS1 footprint** is Traco's TME SIP-4. The pitch and pinout match the B0509S; check the body size against a real part.
- **LED current** is datasheet arithmetic. Measure at least 5 mA per channel on the bench.
- **Back-powering** is arithmetic too; bench test step 4 checks it.
- **M2 self-check.** With Q2 gone, the ATtiny can't read +5V_SAFE back. What it checks instead is still open (M2's next-rev plan).
- **Indicator LEDs** from the ULN2003 board are dropped. The dashboard is meant to show state instead.
- **SPARE channel** is wired to J65 and a floating contact pair. Leave J65 off if nothing uses it.
- **FWD and REV returns** are tied to ISO_GND on the board, as rev A tied them to B1− in the harness.
- **The AQW footprint** is the KiCad 10 copy from the PhotoMOS board; it has not been checked against a part.
- Everything still listed under "Unverified" in `../drive-sevcon-m3/README.md` (today's DAC supply, the MCP4725 address, Sevcon pin 19's input resistance, LP2950 heat with CAN, CAN ground) applies here too.

## Bench test

Traction power off throughout; J63 and J64 not connected to the car for steps 1 to 5.

1. **Isolation.** With nothing powered, measure J60 pin 1 (GND) to J64 pin 2 (ISO_GND): open circuit.
2. **Supply and throttle.** Run steps 1, 3 and 4 of the rev A bench test in `../drive-sevcon-m3/README.md`, reading J60 for J50 and J64 for J51.
3. **Contacts.** Power J60 and J62 with LOOP_5V and M2_OK at 5 V. Drive FWD, REV, FS1 and SPARE high one at a time; each closes only its own J63 pair. Measure the LED current (the drop across its 390 Ω) at 5 mA or more.
4. **Loop open.** Remove LOOP_5V with every command and M2_OK still high. Every J63 pair must read open, and U4's outputs must read low.
5. **OK low.** Restore LOOP_5V, then disconnect M2_OK. Every J63 pair must read open.

## Regenerating

`tools/build.sh` rewrites the symbol library, footprints and schematic from `tools/make_lib.py` and `tools/make_sch.py`, then exports the PDF, SVG and netlist and reruns the BOM, net checks and circuit drawing. **It overwrites any edits made in KiCad**, as on rev A.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```

The files are written in KiCad 7's format so that `kicad-cli` 7 can export them; KiCad 8 and 10 open them as they are.

## Files

| File | What |
|---|---|
| `drive-sevcon-m3-oneboard.kicad_pro` | Project file: open this one in KiCad |
| `drive-sevcon-m3-oneboard.kicad_sch` | Schematic (generated) |
| `m3_oneboard.kicad_sym`, `m3_oneboard.pretty/` | Project symbols and footprints (generated, apart from the AQW footprint) |
| `docs/schematic.pdf`, `docs/schematic.svg` | Schematic exports |
| `docs/circuit.svg` | Circuit redrawn for reading |
| `docs/netlist.net`, `docs/bom.csv`, `docs/net-check.txt` | Netlist, parts list, check results |
| `tools/` | Generators and checks |
