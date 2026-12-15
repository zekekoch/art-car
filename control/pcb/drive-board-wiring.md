# Drive controller wiring — rough, rev 0

11 November 2026. Component and connection level only; no schematic yet. Diagram: `drive-board-wiring.svg`. Parts: `drive-board-bom.csv`.

Status of everything here: proposed, nothing built or bench-tested. Items marked **verify** are assumptions to check on the car.

## Five modules now, one board later

Each module is a small single-sided board with its own Wago 2601 terminals. Jumpers between modules use the net names below; on the final board those jumpers become traces and their terminals disappear.

| Module | What is on it | Bench test that proves it |
|---|---|---|
| M1 Core | Teensy 4.1, diode-OR of 24 V and 12 V, 5 V buck, 3.3 V sensor regulator, CAN transceiver, lights serial out | Runs from either supply alone; talks CAN to the control box |
| M4 Steering | 74AHCT125 buffer, alarm and in-position inputs, angle pot filter | Stepper turns from the Teensy; alarm reads when the shaft is held |
| M5 Brake | Pololu G2 24v13, override mux, current-limit resistor | Actuator follows a position target; current sense reads stall; jumpering APPLY or NEUTRAL overrides the Teensy |
| M3 Sevcon | PhotoMOS x3 (existing rev A board, unchanged) plus a second board: I2C isolator, MCP4725, isolated 9 V regulated to 5 V, optional CAN | Contacts close one at a time; throttle voltage correct with traction off |
| M2 Safety | ATtiny84 watchdog and auto-apply timer, hard-wired neutral and e-stop loop | Halting the Teensy opens all three Sevcon contacts and applies the brake |

That table is also the suggested build order. All five modules now have schematics under `control/pcb/`.

## External connectors

Wago 2601 horizontal blocks, 3.5 mm pitch, built from the 2 to 5 pole parts already on order.

### J1 Power in (M1) — 2601-1104

| Pin | Net | Wire | From |
|---|---|---|---|
| 1 | GND | 16 AWG | 24 V bus negative |
| 2 | GND | 16 AWG | 12 V house negative |
| 3 | +24V_IN | 16 AWG | 24 V bus, through an inline 10 A fuse |
| 4 | +12V_IN | 16 AWG | 12 V house battery, through an inline 10 A fuse |

Pin order changed on 2026-11-20 to suit the M1 board layout. On the M1 rev A board J1 is a WAGO 2601-1104 in the order GND, GND, +24V_IN, +12V_IN, and the brake's VM and GND leave on a WAGO 2601-1102 (J15, in that order), so the 16 AWG wire and 10 A fuses stand. M1's other connectors are Molex SL headers (3 A, 22 AWG at most), which carry signals only. M1's module connectors and their pin order are in `control/pcb/drive-core-m1/README.md`.

The two supplies are diode-ORed into VM, which feeds the buck and the brake H-bridge. Joining them here ties the board ground to the house 12 V ground.

### J2 Brake actuator (M5) — 2601-1102 + 2601-1103

On the M5 rev B board this is two connectors, To actuator motor (J33) and To actuator pot (J34); their pins are in `control/pcb/drive-brake-m5-revB/README.md`, Connectors.

| Pin | Net | Wire | To |
|---|---|---|---|
| 1 | BRAKE_M+ | 16 AWG | PA-14P motor; positive here must retract (brake off) |
| 2 | BRAKE_M- | 16 AWG | PA-14P motor |
| 3 | +3V3_SENS | 22 AWG, shielded | PA-14P pot high end |
| 4 | BRAKE_POT | 22 AWG, shielded | PA-14P pot wiper |
| 5 | GND | 22 AWG, shielded | PA-14P pot low end |

### J3 Steering driver (M4) — 2601-1104 + 2601-1103

| Pin | Net | CL86T terminal |
|---|---|---|
| 1 | +5V | PUL+, DIR+, ENA+ (joined at the driver) |
| 2 | STEP_N | PUL- |
| 3 | DIR_N | DIR- |
| 4 | ENA_N | ENA- |
| 5 | ALARM | ALM+ |
| 6 | INPOS | PEND+ (driver switch 8 on) |
| 7 | GND | ALM- and PEND- |

Outputs sink current, so step is active-low in firmware. 48 V, motor and encoder stay wired directly to the driver.

### J4 Steering angle pot (M4) — 2601-1103

| Pin | Net |
|---|---|
| 1 | +3V3_SENS |
| 2 | STEER_POT |
| 3 | GND |

### J5 Sevcon (M3, isolated side) — 2601-1105 + 2601-1104

This table is the signal list. The M3 schematic splits it across two connectors: FWD, REV, FS1 and their returns are on the existing PhotoMOS board's J2, and THROTTLE, B-, CAN H and CAN L are on J51 of `control/pcb/drive-sevcon-m3-revA`. Sevcon pin 22 (CAN GND) is left unconnected. **The CAN rows below are superseded (3 December 2026):** the Sevcon's CAN port measured isolated from B−, so it must not go through M3's battery-side transceiver. Wire CAN High (Sevcon pin 8), CAN Low (Sevcon pin 15) and CAN Ground (Sevcon pin 22) to a logic-side CAN node instead, with CAN Ground on logic ground and never on B1−. See `docs/vehicle-facts.md`, "CAN port is isolated from B−". The one-board rev B schematic (`control/pcb/drive-sevcon-m3-revB`) puts them on J63 (switches) and J64 (throttle and CAN).

| Pin | Net | To |
|---|---|---|
| 1 | FWD | Sevcon pin 18 |
| 2 | REV | Sevcon pin 11 |
| 3 | FS1 | Sevcon pin 3 |
| 4 | FS1_RTN | E-stop pole 1 (NC), then B1- |
| 5 | THROTTLE | Sevcon pin 19 |
| 6 | SEV_B- | B1- (common for FWD, REV and the DAC) |
| 7 | SEV_CANH | Superseded: not through M3 |
| 8 | SEV_CANL | Superseded: not through M3 |
| 9 | SEV_CANGND | Superseded: not through M3 |

Sevcon pin numbers are from the Gen4 DC guide, table 17 (see `docs/vehicle-facts.md`); `sevcon_pinout_wireside.png` agrees since 2 Dec 2026. Sevcon pin 23 is not CAN Low: it is the termination link. Jumper 23 to 15 to switch in the Sevcon's internal 120 Ω when it is an end of the bus (Gen4 DC guide, table 17). Everything on J5 is at pack potential; keep 4 mm of bare board between it and the rest.

### J6 Control box (M1 and M2) — 2601-1104 + 2601-1102

| Pin | Net | Notes |
|---|---|---|
| 1 | +5V | Powers the box |
| 2 | GND | |
| 3 | CTRL_CANH | Twisted pair with pin 4 |
| 4 | CTRL_CANL | |
| 5 | LOOP_B | To e-stop pole 2. On the M2 schematic this is J9 pin 1 |
| 6 | LOOP_C | Back from e-stop pole 2. J9 pin 2 on M2 |

The cable also carries the FS1_RTN pair for e-stop pole 1, which lands on J5, not here: eight conductors in all.

### J7 Neutral switch (M2) — 2601-1103

| Pin | Net | Switch contact |
|---|---|---|
| 1 | LOOP_A | Common; +5 V through a 100 mA resettable fuse |
| 2 | LOOP_B | NC (closed in drive, open in neutral) |
| 3 | NEUTRAL | NO (closed in neutral) |

### J8 Lights link (M1) — 2601-1102

| Pin | Net | Notes |
|---|---|---|
| 1 | LIGHTS_TX+ | 5 V through a resistor |
| 2 | LIGHTS_TX- | Sunk by a transistor on M1; the optocoupler sits on the lights board |

No ground is shared with the lights board.

## Safety chain

Two independent paths, both in hardware:

1. **Sevcon side:** Sevcon pin 3 → FS1 PhotoMOS contact → e-stop pole 1 → B1-. Pressing the e-stop opens FS1 even if a PhotoMOS has failed shorted.
2. **Board side:** +5 V → fuse → neutral switch NC → e-stop pole 2 → LOOP_C → transistor → +5V_SAFE, which is the only supply for the three PhotoMOS LEDs. The LED current itself flows through both switches, and the transistor conducts only while the ATtiny84 on M2 sees a heartbeat edge every 4 to 30 ms. Lose the loop or the heartbeat and FWD, REV and FS1 all open. After a heartbeat fault M2 stays off until the e-stop or neutral switch is cycled.

Brake behaviour:

| Condition | Brake H-bridge is driven by |
|---|---|
| Normal | Teensy (PWM, DIR) |
| +5V_SAFE drops, neutral off | Auto-apply timer: apply at limited current for about 3 s |
| Neutral switched back to drive | Teensy; no automatic apply |
| Neutral on | Hardware retract until the actuator's internal limit switch stops it |

**Verify:** that fully retracting the PA-14P is mechanically safe for the brake linkage. If not, neutral needs a timed retract instead.

M2 is built from `control/pcb/drive-safety-m2-revA` (chosen 11 November 2026). `drive-safety-m2-hct123` is the 74HCT123 version, kept as a no-code fallback.

## Teensy 4.1 pin map (proposed)

| Pin | Net | Module |
|---|---|---|
| 2 | FWD | M3 |
| 3 | REV | M3 |
| 4 | FS1 | M3 |
| 6 | STEP | M4 |
| 7 | DIR | M4 |
| 8 | ENA | M4 |
| 9 | ALARM (in) | M4 |
| 10 | INPOS (in) | M4 |
| 11 | BRAKE_PWM | M5 |
| 12 | BRAKE_DIR | M5 |
| 14 / A0 | BRAKE_CS | M5 |
| 15 / A1 | BRAKE_POT | M5 |
| 17 / A3 | 24 V sense | M1 |
| 18, 19 | SDA, SCL | M3 |
| 20 / A6 | 12 V sense | M1 |
| 22, 23 | CAN1 TX, RX (control box) | M1 |
| 24 | BRAKE_FAULT (in) | M5 |
| 27 / A13 | STEER_POT | M4 |
| 28 | HEARTBEAT | M2 |
| 29 | LIGHTS_TX | M1 |
| 30, 31 | CAN3 RX, TX (Sevcon, optional) | M3 |
| 32 | SAFE_OK (in) | M2 |
| 33 | NEUTRAL (in) | M2 |

STEER_POT moved from 16/A2 to 27/A13 and HEARTBEAT from 5 to 28 on 2026-11-21, so both sit on the Teensy's lower pin row above their connectors and the M1 board needs fewer wire jumpers. Pins 5 and 16 are now free.

All Teensy pins are 3.3 V only. 5 V signals coming in (SAFE_OK, NEUTRAL) go through dividers.

## Wago 2601 on a milled board

- **Holes and pins:** 1.2 mm holes, two solder pins per pole. Two pins per pole helps on unplated holes, where the pad alone takes the lever force.
- **Wire range:** 26 to 16 AWG per DigiKey; WAGO's page says 14. Treat 16 AWG as the limit.
- **Current:** distributors list 10 to 17.5 A. The brake motor is the only load above 1 A.
- **Not pluggable:** removing a board means opening every lever. Label each wire with its connector and pin.

## Open items

- PA-14P stall current at 24 V and at 12 V, to size the fuses and the current limit.
- Whether Sevcon pin 6 (pot supply) could power the DAC island; this plan uses an isolated DC-DC instead because that pin's voltage is unknown.
- Steering angle sensor mounting on the worm output shaft.
- Control box firmware and CAN message set.
