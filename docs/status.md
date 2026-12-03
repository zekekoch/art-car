# Status

Where each piece of the car stands and what comes next. Read this at the start of a session; update it at the end (`/wrap` does both). One row per thing, one line per row: detail belongs in the board's README.

Last updated 3 December 2026.

## Next step

**M3 rev B on the car:** match today's throttle voltages (0.50 V idle, 1.44 V full, measured at Byron's DAC output against B− on 3 December 2026) at the Sevcon (throttle, Sevcon pin 19) with traction power on. Everything before that has passed on the bench.

## Drive controller boards

Stages, in order: **drawn** (schematic passes ERC) → **laid out** (board passes DRC) → **milled** → **populated** → **bench-tested** (alone) → **system-tested** (with its neighbours) → **on the car**.

| Board | Rev | Folder | Stage | Notes |
|---|---|---|---|---|
| M1 Core | A | `control/pcb/drive-core-m1` | bench-tested, 2 Dec 2026 | Teensy 4.1. A link pad bridged to SDA on 3 Dec; other tight link pads are listed in its README. |
| M2 Safety (ATtiny84A) | A | `control/pcb/drive-safety-m2-attiny` | bench-tested, 2 Dec 2026; system-tested with M1 and M3, 3 Dec 2026 | The board in use. A redesign around the ATtiny1614 is planned and deferred. |
| M2 Safety (74HCT123) | A | `control/pcb/drive-safety-m2` | drawn | No-code fallback. Not planned to be built. |
| M3 Sevcon, one board | B | `control/pcb/drive-sevcon-m3-oneboard` | system-tested with M1 and M2, 3 Dec 2026 | Two hand fixes on the built board (ISO_GND link, SparkFun DAC pin order). U3 (ISO1050) is not fitted and must stay that way. |
| M3 throttle and CAN | A | `control/pcb/drive-sevcon-m3` | drawn; superseded by rev B | Not built. |
| Sevcon PhotoMOS interface | A | `control/pcb/sevcon-photomos-interface` | laid out; superseded by M3 rev B | Not built. |
| M4 Steering | A | `control/pcb/drive-steering-m4` | drawn | |
| M5 Brake | A | `control/pcb/drive-brake-m5` | drawn | Needs the PA-14P stall current at 24 V and 12 V before layout. |

The commit a board was milled from is tagged `<board>-rev<letter>-milled`. M1 rev A has no tag: it was milled between 23 and 25 November 2026 and the files were first committed on 30 November, so no commit is known to match the copper.

## Firmware

| What | Where | State |
|---|---|---|
| Mega sketch running on the car | separate repo, `github.com/zekekoch/loha-drive` | On the MacBook Air, branch `button-drive-dpad-steer` has no upstream and the release-debounce change flashed to the car on 10 November 2026 is uncommitted (checked 3 Dec 2026). |
| M2 Safety firmware | `control/pcb/drive-safety-m2-attiny/firmware` | Flashed and running on the built board. |
| M3 bench sketch | `control/pcb/drive-sevcon-m3-oneboard/docs/m3_bench_test` | Runs on M1's Teensy. |
| Teensy drive firmware | none | Not started. |

## Base vehicle

- Frame measured and drawn, 2 December 2026 (`base vehicle/measure/`).
- Still unread on the car: load plate and serial, motor nameplate, Sevcon label (400 A or 500 A), cell capacity, main fuse. See `docs/vehicle-facts.md`.

## Repo housekeeping still open

- Rename the board folders by revision (`drive-sevcon-m3` → rev A, `-oneboard` → rev B; the same for the two M2 folders). Deferred on 3 December 2026 because another session and KiCad had the M3 folder open.
- Give the M3 rev B README the same Test log / Errata / Next rev sections M1 and M2 have. Its content is there already, under other headings.
- Move the generator code shared by the boards (`sexpr.py` and the SVG writers) into `control/pcb/tools/`.
- Commit and push `loha-drive`; decide whether it moves into this repo.
