# Drive controller M2: Safety

Rev A schematic, 11 November 2026. Not laid out, not built, not bench-tested.

**Fallback version.** The ATtiny84 option in `../drive-safety-m2-revA` was chosen on 11 November 2026. This 74HCT123 version stays as the no-code alternative, and its breadboard layout is still the quickest way to prove the loop and transistor half that both share.

Module 2 of 5 in `control/pcb/drive-board-wiring.md`. It makes +5V_SAFE, the only supply for the PhotoMOS LEDs on M3, and tells M5 when to apply the brake without the Teensy.

- Schematic: `drive-safety-m2-hct123.kicad_sch`, PDF in `docs/schematic.pdf`
- Netlist: `docs/netlist.net` (24 nets)
- Rules check: `docs/erc-report.txt` — 0 errors; all 95 warnings are "library not in the current configuration", because KiCad ran from the disk image with no user profile

## +5V_SAFE needs two things at once

**1. The loop is closed.** The PhotoMOS LED current itself runs through the switches:

`+5V → F1 → J7 pin 1 → neutral switch NC → J7 pin 2 (LOOP_B) → J9 pin 1 → e-stop pole 2 → J9 pin 2 (LOOP_C) → Q2 → +5V_SAFE`

Opening either switch removes the supply directly. No chip or transistor can hold it up.

**2. The watchdog is alive.** U1A is a retriggerable one-shot. Each rising edge on HEARTBEAT restarts a 45 ms pulse (0.45 × R5 × C1), so WD_OK stays high only while edges keep coming. A Teensy pin stuck high or stuck low both time out. WD_OK turns on Q1, which turns on Q2.

Firmware should toggle HEARTBEAT at 100 Hz or faster, from the main control loop and not from a timer interrupt, so a hung loop stops it.

Nothing latches. When the loop closes and the heartbeat returns, +5V_SAFE comes back by itself. The Teensy reads the rail as SAFE_OK and should hold FWD, REV and FS1 off until its own restart checks pass.

## Brake auto-apply

U1B sends M5 an APPLY pulse of about 3 s (0.45 × R14 × C2). M5 extends the actuator at its current limit for that long, then hands the H-bridge back to the Teensy.

| Event | APPLY pulse? |
|---|---|
| +5V_SAFE falls while in drive (e-stop pressed, heartbeat lost, loop wire broken) | Yes |
| Neutral switch turned to neutral | No, and a pulse in progress ends at once |
| Anything while in neutral | No |
| Neutral switch returned to drive while +5V_SAFE is still down | Yes |
| Neutral switch returned to drive with everything healthy | Likely yes — see below |
| Power-up | Not by design; the one-shot's power-up state is not guaranteed |

**Leaving neutral probably fires a pulse every time.** LOOP_B releases U1B's reset a few hundred nanoseconds before Q2 brings +5V_SAFE up, and a reset release with the trigger input still low counts as a trigger. I expect a 3 s brake application each time the switch returns to drive. That is a safe behaviour, but it is a consequence of the timing, not a designed feature; check it on the bench and say if you want it removed.

## LEDs

| LED | Lit when |
|---|---|
| D1 green | Loop closed (neutral switch in drive and e-stop released) |
| D2 green | Heartbeat alive |
| D3 green | +5V_SAFE up |
| D4 yellow | Auto-apply pulse running |

## Connectors

| Ref | Wago part | Nets |
|---|---|---|
| J40 | 2601-1105 | SAFE_OK, HEARTBEAT, GND, +5V, NEUTRAL (1:1 with M1 J10) |
| J7 | 2601-1103 | LOOP_A (switch common), LOOP_B (NC contact), NEUTRAL (NO contact) |
| J9 | 2601-1102 | LOOP_B, LOOP_C (e-stop pole 2; these were J6 pins 5 and 6 in the rough wiring doc) |
| J41 | 2601-1102 | +5V_SAFE, GND (to M3) |
| J42 | 2601-1103 | APPLY, NEUTRAL, GND (1:1 with M5 J31) |

Until the switches exist, link J7 pin 1 to pin 2 and J9 pin 1 to pin 2.

## Breadboard version

`docs/breadboard.md` and `docs/breadboard.svg` lay the same circuit out on an 830-point breadboard with through-hole parts, checked lead by lead against the netlist. `docs/heartbeat_test/` is a sketch that lets a spare Teensy stand in for M1.

## Bench test

Needs only M1 and a meter; the four LEDs show each stage.

1. **Loop.** Power from M1 with both links fitted. D1 on. Pull either link: D1 off.
2. **Watchdog.** Run a sketch that toggles Teensy pin 28 (HEARTBEAT) at 100 Hz. D2 and D3 on, and +5V_SAFE reads about 4.7 V. Halt the sketch: D2 and D3 go off within 50 ms and D4 lights for about 3 s.
3. **Stuck pin.** Hold pin 28 high, then low. D2 must stay off in both cases.
4. **E-stop.** With the heartbeat running, pull the J9 link. D1 and D3 off, D4 on for about 3 s.
5. **Neutral.** Move the J7 link from pin 2 to pin 3. D1 and D3 off, D4 stays off, and NEUTRAL reads about 5 V. Move it back and note whether D4 fires.
6. **Shorted loop.** Short J7 pin 1 to GND for a moment. F1 should trip and the board recover when the short is removed. Watch whether the 5 V rail sags enough to reset the Teensy.
7. **Boot self-test (firmware).** At start-up, withhold the heartbeat and confirm SAFE_OK reads low before starting it. That catches a shorted Q2.

## Unverified

- **Voltage at the PhotoMOS LEDs.** +5V_SAFE sits about 0.3 V below 5 V (F1 plus Q2). The M3 LED resistors were sized for 5 V; check the LED current still meets the AQW210EHA's minimum.
- **Timing values.** 45 ms and 3 s come from the 74HCT123 formula with 10% parts; measure both.
- **C2 must be ceramic.** With 680 k, an electrolytic's leakage would stretch or stall the pulse.
- **Switch wetting current.** The loop carries the PhotoMOS LED current plus about 4 mA. Some 22 mm contact blocks want more at 5 V; gold-flashed or low-level blocks avoid the question.
- **F1 footprint** is unassigned.

## Regenerating

`tools/build.sh` rewrites the schematic from `tools/make_sch.py`, then runs the rules check and exports the PDF and netlist. It overwrites any edits made in KiCad.

```bash
KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
```
