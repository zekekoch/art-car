# Status

Where each piece of the car stands and what comes next. Read this at the start of a session; update it at the end (`/wrap` does both). One row per thing, one line per row: detail belongs in the board's README.

Last updated 31 December 2026.

## Next step

**M5 Brake rev B first: laid out and milled 15 December 2026; populate it and work through the bring-up steps on its site page.** Rev A is gone: its traces were destroyed while desoldering the driver (Zeke, 15 December 2026). `tools/build.sh` on the Mac (KiCad 10) came out clean on the third run that morning: ERC, schematic parity, `check_gaps.py --strict` and the net check. Mill from that build's `fab/`, then populate (0 Ω jumpers JP1 and JP2 on the copper side, driver on socket strips, U1's dot top right from the copper side) and follow the bring-up on `plan/control/m5-brake.html`, which now proves U1 with the driver out before anything else. M1 still needs its spare Teensy fitted and reflashed, after checking M1's rails and To Brake (J13) with no Teensy in. Still owed: tag `m5-revA-milled` on the commit rev A's fab files came from, and `m5-revB-milled` once rev B is cut.

**Wire the four built boards to the car.** M1 to M4 are cabled to each other on the bench (Zeke, 5 December 2026); Byron's Mega, relay module and wiring come out as the boards go in. Every wire that leaves the boards:

- Power: 24 V and 12 V, each through an inline 10 A fuse, to M1's Power in (J1).
- Sevcon: FS1, REV and FWD from M3's To Sevcon switches (J63 pins 1, 3, 5) to Sevcon pins 3, 11 and 18; THROTTLE from M3's To Sevcon throttle (J64 pin 1) to Sevcon pin 19; B− (J64 pin 2) to the Sevcon's B− terminal. Its B− wire (J64 pin 2) was found unconnected on 30 December 2026, because B− is not in the 23-way plug; Zeke reports it connected on 1 January 2027, not yet metered. **Leave J64 unplugged** until THROTTLE to B− on the cable's plug reads about 89 kΩ. THROTTLE does reach Sevcon pin 19 (30 December 2026) (`docs/vehicle-facts.md`, Throttle input). Key switch (Sevcon pin 1) and the contactor coil (Sevcon pins 16, 17) stay on the car's wiring.
- CAN: Sevcon pins 8, 15 and 22 go to the D9 breakout for the CANable and to no board; CAN termination (Sevcon pin 23) is spliced to CAN Low (Sevcon pin 15) near the plug. The cable and adapter side still carries one terminator too many (40 Ω read on 3 December).
- E-stop and neutral: stood in by three latching single-pole buttons for now (Zeke, 5 December 2026): one between FS1 return (M3 J63 pin 2) and B1−, one across M2's To E-stop (J9 pins 1 and 2), one across LOOP_A and LOOP_B on M2's To Neutral (J7 pins 1 and 2). An on/off button there opens the contacts with no brake apply, but NEUTRAL (J7 pin 3) stays low, so the Teensy never reads neutral. A real e-stop with two NC blocks is needed before anyone drives.
- Steering: M4's To CL86T (J3) to the driver (M4's bench test passed 31 December 2026). Load M4's own sketch first. Read the alarm polarity, the 5V / 24V selector, SW6 and SW8 while there.
- Brake: a Cytron MDD20A straight from M1 until M5 exists (`control/pcb/drive-brake-m5-revB/README.md`).

Then, with traction power on and the wheels off the ground, match the throttle voltages (0.50 V idle, 1.44 V full, measured at Byron's DAC output against B− on 3 December 2026) at the throttle input (Sevcon pin 19). The drive firmware is at stage 0, logic and host tests only (`control/firmware/drive`), so the M3 bench sketch is still what exercises the Sevcon.

## Drive controller boards

Stages, in order: **drawn** (schematic passes ERC) → **laid out** (board passes DRC) → **milled** → **populated** → **bench-tested** (alone) → **system-tested** (with its neighbours) → **on the car**.

| Board | Rev | Folder | Stage | Notes |
|---|---|---|---|---|
| M1 Core | A | `control/pcb/drive-core-m1` | bench-tested, 2 Dec 2026, except CAN | Teensy 4.1; the fitted one died 12 Dec 2026 with M5's reversed U1 (M5 README, Errata). 16 Dec 2026: +5V short (copper bridge to Q1) cleared. 30 Dec 2026: U3 fitted (MCP1700-3302E/TO; the first new one was faulty), +3V3_SENS 3.3 V alone and with M5 (README Test log). U4 (CAN transceiver) fitted 4 Dec 2026, removed untested 30 Dec 2026 after it shorted the main +3V3 to GND (0.8 Ω); U4 now empty, CAN untested: README, Bench test: CAN, sketch `docs/m1_can_test`. A link pad bridged to SDA on 3 Dec; other tight link pads are listed in its README. |
| M2 Safety (ATtiny84A) | A | `control/pcb/drive-safety-m2-revA` | bench-tested, 2 Dec 2026; system-tested with M1 and M3, 3 Dec 2026 | The board in use. A redesign around the ATtiny1614 is planned and deferred. |
| M2 Safety, surface-mount layout | A | `control/pcb/drive-safety-m2-smd` | routed, 5 Dec 2026; not ready to mill | Rev A's circuit on 58 x 47 mm (rev A is 92 x 80 mm): SOIC ATtiny84A and 1206 parts on the copper side, 4 wire links. DRC clean; 15 mill-gap places still to clear (README, Still to do). Size estimate for M1 to M4 together: `control/pcb/four-boards-size-estimate.md` (two blanks). |
| M2 Safety (74HCT123) | A | `control/pcb/drive-safety-m2-hct123` | drawn | No-code fallback. Not planned to be built. |
| M3 Sevcon, one board | B | `control/pcb/drive-sevcon-m3-revB` | system-tested with M1 and M2, 3 Dec 2026 | Two hand fixes on the built board (ISO_GND link, SparkFun DAC pin order). U3 (ISO1050) is not fitted and must stay that way. |
| M3 throttle and CAN | A | `control/pcb/drive-sevcon-m3-revA` | drawn; superseded by rev B | Not built. |
| Sevcon PhotoMOS interface | A | `control/pcb/sevcon-photomos-interface` | laid out; superseded by M3 rev B | Not built. |
| M4 Steering | A | `control/pcb/drive-steering-m4` | bench-tested, 31 Dec 2026 | README steps 1 to 4 passed on M1 with 24 V, after U1, found blown, was replaced (Test log); three of its pads are repaired with wire. Next: README steps 5 to 7 with the CL86T, after building and loading `docs/m4_bench_test`. 70 x 58 mm, five wire links. Bench sketch `docs/m4_bench_test`. One hairline bridge beside R10 cut by hand; cause: Bantam's 1/32" end mill (README Errata, `docs/bench.md`). Next rev moves four tracks away from pads for it. Kept a separate board from M5 (decision of 3 Dec 2026). Alarm polarity open. D1 (green) and D2 (red) are fitted the other way round from the drawing; leave them until it is settled. The angle pot's 3-pin SL (70543-0002) is not in the DigiKey owned list; `docs/bench.md` says 3-pin SL is owned. |
| M5 Brake | B | `control/pcb/drive-brake-m5-revB` | populated; bring-up steps 0 to 4 passed 16 Dec 2026; +3V3_SENS 3.3 V from M1 30 Dec 2026; stall current (step 5) not yet measured; Teensy control (step 6) begun 30 Dec 2026, pot rewired: BRAKE_POT 0.16 V retracted, 0.48 V extended (rises with extension); still open: stall current, M2 driving APPLY and NEUTRAL (README Test log) | 54 x 66 mm, no wire links (two 0 Ω 2512 jumpers, JP1 and JP2), ten test pins for 1 x 1 jumper-wire caps, 1 k in series with BRAKE_PWM and BRAKE_DIR, override LED (D3), Pololu G2 24v13 on socket strips. To actuator pot (J34) is on the bottom edge. Mac build clean 15 Dec 2026: ERC, parity DRC, `check_gaps.py --strict`, net check (README, What has and has not been checked). R7 (22 k) is a placeholder: rev A read VREF 0.275 V, about 5.6 A. |
| Logic board (M1 + M2 + M4) | A | `control/pcb/drive-logic-revA` | laid out, 28 Dec 2026, in a cloud session; not milled | 115 x 75 mm, no wire links, thirteen 0 Ω jumpers, and a header for thirteen spare Teensy pins (J21). To CL86T driver (J403) became ten pins, one per driver terminal, on 31 Dec; the Mac build of 29 Dec was before that. Next: run `tools/build.sh` on the Mac, then mill it. The Teensy's pins changed (table in its README), so sketches and the drive firmware need the new numbers first. One supply reading, so the Teensy cannot tell the 24 V feed from the 12 V one. |
| Outputs board (M3 + M5, power entry, 5 V converter) | A | `control/pcb/drive-outputs-revA` | laid out, 28 Dec 2026, in a cloud session, and re-laid the same day to the Logic board's layout rules; not milled | 104 x 75 mm, no wire links, ten 0 Ω jumpers. Builds clean on the Mac, 30 Dec (README, checks). B− got its own connector (J364) on 30 Dec and the throttle joined Sevcon signals (J363). Next: mill it. Throttle filter values and R507 are placeholders. |
| Two-board controller (Logic: M1 + M2 + M4; Outputs: M3 + M5) | — | `control/pcb/drive-two-board` | placement study, 19 Dec 2026, connectors moved to the edges 28 Dec; both boards are now laid out and have their own rows | Placement at 115 x 75 and 96 x 75 mm. Link between them: 16 conductors on a 2 x 8 box header. Parts order in `order-digikey.csv`. Power in and the 5 V converter are on the Outputs board (Zeke, 28 Dec 2026). Throttle by filtered PWM; the throttle input (Sevcon pin 19) still to measure. |
| M5 Brake | A | `control/pcb/drive-brake-m5` | milled 11 Dec 2026; destroyed 15 Dec 2026 desoldering the driver; superseded by rev B | Bring-up reached step 3 on 12 Dec 2026, when U1, fitted backwards, burned and killed M1's Teensy (README Errata and Test log). |

The commit a board was milled from is tagged `<board>-rev<letter>-milled`. M1 rev A has no tag: it was milled between 23 and 25 November 2026 and the files were first committed on 30 November, so no commit is known to match the copper.

## Firmware

| What | Where | State |
|---|---|---|
| Mega sketch running on the car | separate repo, `github.com/zekekoch/loha-drive` | On the MacBook Air, branch `button-drive-dpad-steer` has no upstream and the release-debounce change flashed to the car on 10 November 2026 is uncommitted (checked 3 Dec 2026). The iMac has no clone of it (checked 3 Dec 2026). |
| M2 Safety firmware | `control/pcb/drive-safety-m2-revA/firmware` | Flashed and running on the built board. |
| M3 bench sketch | `control/pcb/drive-sevcon-m3-revB/docs/m3_bench_test` | Runs on M1's Teensy. Reflashed onto the Teensy 4.1 at the iMac on 5 Dec 2026, after the gamepad test. |
| M3 Sevcon test sketch | `control/pcb/drive-sevcon-m3-revB/docs/m3_sevcon_test` | Written 1 Jan 2027 for the first test on the real Sevcon, wheels off the ground. Desktop simulation only, not yet built with Teensyduino or run. |
| M4 bench sketch | `control/pcb/drive-steering-m4/docs/m4_bench_test` | Written 4 Dec 2026; checked for syntax on a laptop compiler only, not yet built with Teensyduino or run. |
| Gamepad mapping test | `control/firmware/gamepad_map` | Runs on a Teensy 4.1. Every control of the 8BitDo SN30 Pro USB mapped on 5 Dec 2026 (its README, Test log). `xinput_pad.h` is the USB host driver the drive firmware will use. |
| Teensy drive firmware | `control/firmware/drive` | Stage 0: drive logic and host tests pass (4 Dec 2026); not yet built for or run on the Teensy. Gamepad input will come from `control/firmware/gamepad_map/xinput_pad.h`. |

## Base vehicle

- Frame measured and drawn, 2 December 2026 (`base vehicle/measure/`).
- The steering stepper is not attached to the steering column (Zeke, 5 December 2026), so the car cannot be driven yet; steering tests turn the motor only.
- Still unread on the car: load plate and serial, motor nameplate, Sevcon label (400 A or 500 A), cell capacity, main fuse. See `docs/vehicle-facts.md`.

## Repo housekeeping still open

- Move the generator code shared by the boards (`sexpr.py` and the SVG writers) into `control/pcb/tools/`.
- Generate each site page's connector rows from its board README, so the pin orders are written once. Today the site pages copy them by hand.
- Commit and push `loha-drive`. It stays a separate repo as the Mega's archive (decision of 4 December 2026).
