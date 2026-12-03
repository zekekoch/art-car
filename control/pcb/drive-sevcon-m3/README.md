# Drive controller M3: Sevcon throttle and CAN isolation

Rev A schematic, 11 November 2026. Not laid out, not built, not bench-tested.

M3 is two boards:

1. **`../sevcon-photomos-interface` rev A**, already designed and laid out: the FWD, REV and FS1 contacts. It needs no change.
2. **This board**: the throttle DAC on an isolated supply, and an optional isolated CAN transceiver.

With both in place, nothing connects the Teensy's ground to the battery negative. Today the MCP4725's ground ties them together.

- Schematic: `drive-sevcon-m3.kicad_sch`, PDF in `docs/schematic.pdf`
- Netlist: `docs/netlist.net` (18 nets)
- Rules check: `docs/erc-report.txt` — 0 errors; all 63 warnings are "library not in the current configuration"

## Circuit

- **Isolated supply.** PS1 (Mornsun B0509S-1WR3) turns the board's 5 V into an isolated 9 V. U2 (LP2950-5.0) regulates that to 5.0 V. R1 and the green LED D1 draw about 10 mA so the converter always has its minimum load.
- **Why not the B0505S from the earlier parts list.** The MCP4725 uses its supply as its reference, so throttle voltage is proportional to it. An unregulated 5 V converter sits well above 5 V at this light load, which would shift the throttle scale and could exceed the DAC's 5.5 V limit. 9 V into a regulator gives a fixed 5.0 V.
- **I2C isolator.** U1 (ISO1540) carries SDA and SCL across. Its Teensy side runs from 3.3 V and uses the pull-ups on M1; R2 and R3 are the pull-ups on the isolated side.
- **DAC.** A1 is an MCP4725 breakout on header pins: the one on the car, or an Adafruit 935. A0 is tied low.
- **Output.** R4 (470 Ω) and C6 filter the DAC output. R5 (100 k) pulls THROTTLE to 0 V whenever this board has no power.
- **CAN: do not fit.** U3 (ISO1050) with its capacitors, R6, R7 and JP1. Measured 3 December 2026: the Sevcon's CAN port is already isolated from B− and referenced to CAN Ground (Sevcon pin 22), so U3, whose bus side is on B1−, would share no reference with it. See `docs/vehicle-facts.md`, "CAN port is isolated from B−".

## Connectors

**J50, from M1 J11** (WAGO 2601-1104 + 2601-1103)

| J50 | Net | M1 J11 pin |
|---|---|---|
| 1 | +5V | 1 |
| 2 | GND | 2 |
| 3 | +3V3 | 3 |
| 4 | SDA | 7 |
| 5 | SCL | 8 |
| 6 | SEV_CAN_TX | 9 |
| 7 | SEV_CAN_RX | 10 |

**J51, Sevcon side** (WAGO 2601-1104) — battery potential

| J51 | Net | To |
|---|---|---|
| 1 | THROTTLE | Sevcon pin 19 |
| 2 | ISO_GND | B1− |
| 3 | SEV_CANH | Sevcon pin 8 (optional) |
| 4 | SEV_CANL | Sevcon pin 15 (optional) |

Sevcon pin 23 is not CAN Low: it is the termination link. Jumper 23 to 15 to switch in the Sevcon's internal 120 Ω when it is an end of the bus (Gen4 DC guide, table 17).

## Wiring the existing PhotoMOS board into the new system

| PhotoMOS J1 | Signal | Comes from |
|---|---|---|
| 1 | GND | M1 J11 pin 2 |
| 2 | FWD | M1 J11 pin 4 |
| 3 | REV | M1 J11 pin 5 |
| 4 | FS1 | M1 J11 pin 6 |
| 5 | SPARE | not connected |
| 6 | +5 V | **M2 J41 pin 1 (+5V_SAFE)**, not M1's +5V |

On its Sevcon side (J2), FWD_B and REV_B go straight to B1−. **FS1_B goes through e-stop pole 1 and then to B1−.**

**PhotoMOS LED current from +5V_SAFE.** The rail sits about 0.3 V below 5 V. With the board's 390 Ω resistors that gives about 6.7 mA typical and 5.0 mA worst case. The AQW210EHA needs 3.0 mA to turn on and Panasonic recommends at least 5 mA, so rev A works unchanged.

## Throttle behaviour on faults

| Condition | Throttle pin |
|---|---|
| Teensy running | DAC value |
| This board unpowered, or its isolated supply failed | 0 V (R5) |
| Teensy halted | Last DAC value stays. FWD, REV and FS1 are open because +5V_SAFE is down, so the Sevcon ignores it |
| DAC power-up | Whatever is stored in the MCP4725's EEPROM. Write 0 to the EEPROM once |

## Bench test

Traction power off throughout; J51 not connected to the car for steps 1 to 4.

1. **Supply.** Power J50 pins 1 and 2 from 5 V. D1 lights. Measure ISO_5V against J51 pin 2: 4.95 to 5.05 V.
2. **Isolation.** With power off, measure resistance from J50 pin 2 (GND) to J51 pin 2 (ISO_GND): open circuit.
3. **DAC.** From the Teensy, scan I2C and note the address. Write 0, 2048 and 4095; J51 pin 1 should read about 0 V, 2.5 V and 5.0 V.
4. **Unpowered.** Remove 5 V. J51 pin 1 reads 0 V.
5. **On the car.** Before connecting pin 1, measure the voltage the present DAC puts on Sevcon pin 19 at zero and full throttle. The new board must reproduce those two values.

## Unverified

- **The supply voltage of today's DAC.** If the Mega feeds it something other than 5.0 V, the firmware's throttle scale needs adjusting. Step 5 of the bench test settles it.
- **MCP4725 address and header order** on the breakout that is on the car.
- **Throttle (Sevcon pin 19) input resistance.** R4 adds 470 Ω in series; against a typical analog input that is a negligible error, but I have not found the figure in the Gen4 manual.
- **LP2950 heat with CAN fitted.** The ISO1050 can draw 50 to 70 mA from the isolated 5 V. The regulator then dissipates about 0.3 W, which a TO-92 handles but runs warm. Without CAN the load is under 20 mA.
- **CAN ground: settled 3 December 2026, and this design had it wrong.** It assumed the transceiver's ground, ISO_GND, reaches the Sevcon's CAN port through B1−, and left CAN Ground (Sevcon pin 22) unconnected. The port is isolated from B−, so there is no such path. Do not fit U3; wire the Sevcon's CAN to a logic-side transceiver with CAN Ground (Sevcon pin 22) on logic ground. See `docs/vehicle-facts.md`.
- **PS1 and A1 footprints** are unassigned here; rev B (`../drive-sevcon-m3-oneboard`) assigns them.
- **The J50 table** above doesn't match M1 rev A's J11 order (GND, SDA, SCL, FWD, REV, FS1, +3V3, +5V). Rev B follows M1.

## Next rev plan

Decided with Zeke on 1 December 2026: the next M3 is **one board** instead of the PhotoMOS board plus this one, so there are fewer boards, cables and connectors to deal with.

**The one-board schematic is drawn** (rev B, 2 December 2026) in `../drive-sevcon-m3-oneboard`, with every part's footprint assigned. It is not laid out yet. This folder and the PhotoMOS board stay as rev A. The plan below is what that schematic follows; its README has the pin tables, the LED current and back-powering numbers, and the open items.

- **Two zones, one wide gap.** The isolation boundary doesn't fall between "relays" and "throttle": both straddle it. The logic zone holds the 74HCT08, the PhotoMOS LED side, the Teensy side of the I2C isolator and the DC-DC input, all on the Teensy's ground. The battery zone holds the PhotoMOS contacts, the DAC, its regulator, the isolated side of the I2C isolator and the optional CAN transceiver, all on traction battery negative (B1-). Only the PhotoMOS parts, the ISO1540 and the isolated DC-DC bridge the gap. Make the gap well over the 4 mm in the layout rule below, with no copper in it and nothing routed under the bridging parts; a milled slot under the isolators is worth considering.
- **74HCT08 replaces the ULN2003**, as in M2's next-rev plan (`../drive-safety-m2-attiny/README.md`): powered from the loop-gated 5 V, each gate ANDs a Teensy pin with M2's OK signal and drives its PhotoMOS LED directly.
- **Target blank:** Zeke's 3 x 4 inch (76 x 102 mm) PCB. A rough estimate from the call is about 40 x 50 mm for the relay part and 35 x 45 mm for the throttle part, roughly 50 x 70 mm together before the gap; check that once laid out.

Background from the call, not decided:

- SOIC surface-mount parts are fine if they mill cleanly on the Othermill.
- Connectors: leaning toward WAGO PCB lever terminals over screw terminals, because screws can loosen under vibration, or toward locking pluggable connectors so the board comes out without undoing every wire. Still open: the rev B schematic uses WAGO placeholders and swaps to Micro-Fit with one setting.

## Layout rule

Everything named ISO_ or SEV_ is at battery potential. Keep 4 mm of bare board between it and any Teensy-side copper, with no tracks under U1, U3 or PS1, as on the PhotoMOS board.

## Regenerating

`tools/build.sh` rewrites the schematic from `tools/make_sch.py` and `tools/make_lib.py`. It overwrites any edits made in KiCad.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```
