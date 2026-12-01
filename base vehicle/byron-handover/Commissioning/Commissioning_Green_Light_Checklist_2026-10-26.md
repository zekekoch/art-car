# Loha Dragon — Traction Commissioning & Operational Green-Light Checklist

**Record date:** 2026-10-26  
**Project:** Loha Dragon | Sevcon Gen4 DC SepEx | Taylor-Dunn brushed separately excited DC motor  
**Status:** **FUNCTIONAL TRACTION DEMONSTRATED — NOT OPERATIONALLY GREEN-LIT**  
**Frozen software baseline:** v2.4.34 direction-unlock architecture, **locally modified as-operated build**  
**Supporting object register:** `Loha_Dragon_SVT_Object_Register_Frozen_Baseline_2026-10-26.xlsx`

> **Evidence discipline.** “Pass” means the thread reports a successful functional result, not a qualified safety test. Measurements marked *historical* are not presumed to remain current. Every hold point requires recorded evidence. No safeguard should be bypassed merely to obtain movement.

## 1. Freeze record and discrepancy to resolve

- **Forward drive: functional pass.** The wheels engaged after the Sevcon `0x2910` throttle **End Voltage 1** was changed from 4.5 V to **1.5 V**.
- **Reverse drive: functional pass.** Weak reverse response ceased after `0x2920:06` **Maximum Speed Reverse** increased from approximately 500 to **1,000 RPM**.
- **Operator controls: functional pass as last reported.** PS2 Forward / Reverse, R1/FS1, Triangle/DAC; L1 brake earlier demonstrated, steering clockwise earlier demonstrated. Counterclockwise steering requires a fresh acceptance test.
- **GPIO in the last *working local firmware*:** `PIN_SEVCON_FWD=6`, `PIN_SEVCON_REV=5`, `PIN_SEVCON_FS1=4`, each active LOW through isolated relay NO contacts.
- **CRITICAL archive mismatch:** The previously generated v2.4.34 ZIP's `LohaDriveConfig.h` has FWD=5 and REV=6. The user intentionally swapped those pins locally. **Back up the actual compiled/run sketch and header, not just the ZIP**, and record toolchain/library versions, a cryptographic checksum, and the controller's DVT/SVT configuration export.
- **Current Triangle is NOT progressive.** The frozen code uses `DRIVE_THROTTLE_MODE=0`, `DRIVE_LOW_DAC_COUNTS=1195` (~1.45–1.46 V observed), `DRIVE_MAX_DAC_COUNTS=1229`; neutral is about 410 counts (~0.50 V). The current `0x2910` 1.5 V endpoint means the button commands **near full normalized demand** (~0.92–0.94 p.u.), no longer the intended 20%. Any 20% claim derived from the old 4.5 V endpoint is superseded.
- A later discussion proposed `0x2910` **End Voltage = 4.0 V** and progressively increasing Triangle demand. **Neither is implemented or validated.** They belong in a new development branch after the freeze.

## 2. Current hardware/control architecture

| Stage | Hardware / configuration | Last supported evidence |
|---|---|---|
| Operator input | Wireless PS2 Lynxmotion V4, Mega 2560 SPI ICSP / ATT D53 | Recognized LY=0 Forward, LY=255 Reverse, R1, L1, Triangle |
| Forward | Mega **D6** → relay CH1 active-LOW isolated NO → Sevcon connector **pin 18** to **B1−** | Working local arrangement |
| Reverse | Mega **D5** → relay CH2 active-LOW isolated NO → Sevcon connector **pin 11** to **B1−** | Working local arrangement |
| FS1 | Mega **D4** → relay CH3 active-LOW isolated NO → Sevcon connector **pin 3** to **B1−** | Accepted direction, R1, ~250 ms stabilization |
| DAC | MCP4725, I²C 0x40 → Sevcon analog input 1 connector **pin 19**, common reference | 0x2220 ~1.4–1.45 V at demand |
| Brake | L1 → MDD10A D8 direction, D9 PWM; PA-14P A0 feedback | Released A0 ~46–49, applied ~140–142 |
| Steering | Right joystick → CL86T D10/D11 | Earlier clockwise functional; CCW not signed off |
| Power | Independent supply to Arduino; 16S LiFePO₄ pack with BMS | Relay cycling stopped after supply isolation |
| CAN | Sevcon node 1, 500 kbit/s; IXXAT USB-to-CAN | DVT/SVT communication established |

**Do not transpose connector pins from unrelated Sevcon PMAC 35-pin wiring drawings.** The cited pin numbers above are from the project's established 634F75601 wiring and should be verified against the exact installed connector documentation.

## 3. Observed Sevcon commissioning milestones

| Order | Observation | Interpretation |
|---|---|---|
| 1 | `0x3300:01=0x2121`, `:02=0x2122`, `:03=0x2123`; inputs 4–11 to `0x21FF` | Only local Forward, Reverse, FS1 application objects mapped |
| 2 | `0x2120` Drive Enable, `0x2124` Seat Switch, `0x2125` Handbrake historically INACTIVE | Not automatically faults; later traction worked. Their requirements should still be documented |
| 3 | `0x2902` Seat Switch Delay = 2 s | Delay; not a seat-authorization override |
| 4 | `0x1600:00=0`, `0x1601:00=0`, stored `0x21240001`; `0x1400:01=0x80000000` | Inspected RPDO mapping counts zero and PDO disabled; stored Seat Switch mapping does not actively supply permission |
| 5 | `0x2220` measured ~1.4–1.45 V and `0x2620` ~0.19 with the OLD 4.5 V endpoint | Earlier calibration, superseded |
| 6 | Throttle fault `0x4981`, prior `0x454A` bridge enable delay, `0x4EC2` pulsing disabled | Historical events; a clean current fault-history capture remains outstanding |
| 7 | Sevcon `0x2910` End Voltage 1 changed to **1.5 V**; Forward wheels engaged | Current known-working throttle profile |
| 8 | Forward throttle `+0.92`, Reverse `−0.91`, direction Forward / `0xFFFF`, torque clamp 50 | Signed demand and controller recognition demonstrated; 0xFFFF likely signed −1, encoding not independently verified |
| 9 | Forward target +1850 RPM vs Reverse −495 RPM with Reverse max near 500 RPM | Pre-correction disparity, NOT current target |
| 10 | `0x2920:06` Reverse Maximum Speed changed to **1000 RPM**; Reverse became operational | Latest confirmed corrective change |

**Important:** The correction to Reverse maximum speed establishes operational response, not that actual reverse shaft torque, armature current, or acceleration increased in proportion.

## 4. Outstanding commissioning gates

### A. Configuration, electrical integration, fail-safe control — mandatory

- [ ] **G01 Freeze reproducible files.** Save the actual locally compiled `.ino`, `.h`, pin wiring, board configuration, Arduino core/library versions, checksum, serial startup identifier, and Sevcon DVT/SVT backup. Confirm the FWD/REV swap is reflected everywhere in the archived local build.
- [ ] **G02 Resolve connector reliability.** Replace or secure loose relay/Arduino connector contacts with mechanically retained connectors; continuity test, strain relief, vibration testing, and harness labeling.
- [ ] **G03 Power integrity.** Validate the independent Arduino supply under startup, relay pickup, actuator motion, and motor power switching. Record voltage/ripple, brownout-reset count, and grounding topology; do not allow motor-current return through Arduino signal ground.
- [ ] **G04 Independent emergency shutdown.** Implement and verify a hardware means to remove traction independent of the wireless PS2, Arduino firmware, and relay-command logic. Establish a fail-safe return to neutral on restart and after every trip.
- [ ] **G05 Detect contact faults.** Consider relay NO contact feedback / welded-contact detection for FWD, REV, and FS1; verify no simultaneous direction contact closure or uncontrolled contactor behavior.
- [ ] **G06 PS2/DAC fault tests.** Verify loss of PS2 packets, receiver brownout, stuck buttons, I²C DAC failure, throttle-wire open/short, controller reset, R1 release, L1 actuation, and startup with Triangle held. Document exact output and recovery sequence.

### B. Traction control and propulsion limits — mandatory

- [ ] **G07 Validate present throttle scaling.** With the current **1.5 V** Sevcon endpoint and ~1.45 V Triangle DAC, measure actual 0x2620, acceleration, current, and run-on. Current fixed command is near full scale—not 20%. Implement a safe controlled reduced-demand test mode only as a separately reviewed revision, not by overriding controller protections.
- [ ] **G08 Progressive Triangle design (future branch).** Define a predictable press-and-hold throttle ramp, maximum and minimum voltages, rise/fall rates, prompt release-to-neutral, braking override, re-press latch, failsafe resets, and operator feedback. Decide whether **4.0 V endpoint** will be used only after proving matching DAC range and protection behavior. Keep current v2.4.34 frozen.
- [ ] **G09 Motor current validation.** Record measured armature current and field current in both directions, under controlled low load and transient conditions. Reassess reported **300 A armature / 30 A field limits** against actual motor plate, field winding thermal rating, cabling, controller, fuses, and BMS.
- [ ] **G10 Speed sensing and overspeed.** Validate 64-PPR reported speed sensing, sign, direction, measured vs independent tachometer RPM, loss-of-encoder reaction, forward/reverse max speed, and overspeed control. Previously reported **5000 RPM** is not accepted as safe without motor-specific evidence.
- [ ] **G11 Reverse-transition protection.** v2.4.34 removed the persistent direction lock. Validate a **verified motor-stopped** condition before direction reversal, using actual speed feedback or an independent proof-of-stop mechanism. Opening FS1/neutral DAC alone does not prove zero speed.
- [ ] **G12 Drivability parameters.** Record complete `0x2920` forward/reverse limits and acceleration/deceleration settings, active profile selection (`0x2921/0x2922` if applicable), current limits, torque clamp behavior. Reconfirm Reverse max = **1000 RPM**.
- [ ] **G13 Battery DC bus and BMS.** Validate 16S LiFePO₄ nominal 51.2 V, DC link, precharge, contactor, battery current/regen settings (`0x2870`/`0x2871` previously reported 25/0 A), voltage cutbacks, fuse sizing and BMS 250 A continuous/375 A trip claims under operating load.

### C. Brake, steering, environment, diagnostics — mandatory

- [ ] **G14 Brake acceptance.** Measure actual braking force, stopping distance, actuation/release times, stroke limit, fault response, hold capacity, mechanical backup and behavior on supply loss. A0 position readings alone do not prove safe braking.
- [ ] **G15 Steering acceptance.** Re-test both clockwise and counterclockwise movement, calibrated center, soft/hard stops, right-stick deadband, loss-of-command response and CL86T behavior. The earlier counterclockwise failure has no final recorded closeout.
- [ ] **G16 Thermal and sensor validity.** Investigate earlier reported Sevcon heatsink **103–111 °C** despite being cool to touch and motor temperature **−40 °C**. Confirm sensors, scaling and safe cutbacks. Do not disable temperature protections to make tests pass.
- [ ] **G17 Active faults after success.** Capture `0x5300` current faults, fault history (including `0x4981`, `0x454A`, `0x4EC2`) after a successful controlled Forward/Reverse session; log fault onset and behavior, not merely the Arduino `fault=0x0`.
- [ ] **G18 Full synchronized trend.** Record NMT state, `0x2120`/`0x2121`/`0x2122`/`0x2123`/`0x2124`/`0x2125`, `0x2220`, `0x2620`, `0x4604` direction, actual current, commanded current, velocity, torque, DC link and temperatures in each direction. Distinguish a configured limit, a modeled estimate, and an actual sensor reading.
- [ ] **G19 Seat and Drive Enable requirements.** The last observed `0x2124` and `0x2120` were inactive, despite subsequently demonstrated wheel movement. Determine by configuration documentation whether they are intentionally unimplemented or required for the final vehicle safety case. **Do not jumper or defeat them to obtain motion.**
- [ ] **G20 Test plan and release evidence.** Complete traction-isolated I/O checks, secured raised-wheel runs, then supervised controlled low-load tests, then progressively increased loads. Record acceptance criteria, stop conditions, logs, test signoff, and emergency procedures. No public-road or occupied-vehicle operation before safety review.

## 5. Operational green-light matrix

| Domain | Evidence present | Release status |
|---|---|---|
| PS2 directional recognition | Forward and Reverse accepted | Functional PASS only |
| Forward traction | Wheels engaged | Functional PASS only |
| Reverse traction | Operational at `0x2920:06 = 1000 RPM` | Functional PASS only |
| FS1 sequence and DAC | Earlier DVT + operator logs | Functional PASS only |
| Independent Arduino power | Clicking resolved with dedicated supply | Functional PASS; load/EMC verification open |
| Braking | Actuator responds, A0 tracks | **HOLD** for stopping performance/fail-safe |
| Steering | CW verified; CCW historically failed | **HOLD** |
| Motor current and field protection | Limits reported, actuals absent | **HOLD** |
| Encoder/overspeed, direction reversal | Not validated | **HOLD** |
| Throttle fault & scaling | Near-full throttle current calibration | **HOLD** |
| Emergency-stop architecture | Not independently validated | **HOLD** |
| Fault/thermal/current logging under load | No complete post-success capture | **HOLD** |
| Vehicle operational release | All mandatory criteria not met | **NOT APPROVED** |

## 6. Reproducible snapshot / next work package

1. Export full Sevcon parameter snapshot and exact running Arduino build before edits.
2. Verify all settings in the accompanying Excel object register; correct rows only against new DVT readings with date/time, operator and controller state recorded.
3. Keep **v2.4.34 frozen** while creating a *separate future branch* for the requested progressive Triangle accelerator.
4. Resolve high-risk commissioning gates before any loaded vehicle use.

**Final disposition:** Functional bidirectional traction achieved. Formal operational green light remains **withheld pending safety and envelope commissioning evidence**.
