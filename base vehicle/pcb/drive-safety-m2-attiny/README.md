# Drive controller M2 Safety: ATtiny84 option

Rev A, 11 November 2026. Chosen on 11 November 2026 over `../drive-safety-m2` (74HCT123), which stays as the no-code fallback. Not laid out, not built, not flashed.

- Schematic: `drive-safety-m2-attiny.kicad_sch`, PDF in `docs/schematic.pdf` — rules check 0 errors, 27 nets
- Firmware: `firmware/m2_safety.c` and `firmware/m2_logic.h` — compiles to 710 bytes for the ATtiny84A; 17 scenario checks pass on the desktop (`make -C firmware test`)
- Breadboard: `docs/breadboard.svg` and `docs/breadboard.md` — all 70 leads match the netlist

## What is the same in both

The loop. PhotoMOS LED current flows `+5V → F1 → neutral switch NC → e-stop pole 2 → Q2 → +5V_SAFE`. Opening either switch removes the supply with no chip involved. Q1, Q2 and every loop part have the same values and references in both schematics, and both use the same connectors, so M1, M3 and M5 don't change.

## Side by side

| | 74HCT123 | ATtiny84 |
|---|---|---|
| Parts on the board | 27 | 28, plus a 6-pin programming header |
| Code | none | about 175 lines of C |
| Programming step | none | ISP programmer, once per chip |
| Heartbeat stops | off within about 45 ms | off within about 31 ms |
| Heartbeat stuck high or low | caught | caught |
| Heartbeat far too fast | **not caught** | caught (edges closer than 4 ms) |
| After a heartbeat fault | re-enables as soon as the heartbeat returns | stays off, red LED on, until the e-stop or neutral switch is cycled (one constant turns this off) |
| E-stop pressed | off, 3 s brake apply | same |
| E-stop released | re-enables | same |
| Switch to neutral | off, no apply, a running apply ends | same |
| Back to drive, all healthy | **probably a 3 s apply** (timing side effect) | no apply |
| Back to drive, e-stop still pressed | 3 s apply | no apply (the brake was applied when the e-stop was pressed) |
| Timing set by | R × C, about ±15% | constants in code; internal oscillator, about ±10% uncalibrated |
| Checks its own output transistor | no | yes: +5V_SAFE must read low whenever enable is low; red LED blinks if not |
| Chip hangs or fails | output can stick high; loop still cuts power | internal watchdog resets it in 120 ms and it comes back latched off; a dead chip floats enable low |
| Evidence so far | schematic and netlist check | schematic and netlist check, firmware compiled, logic tested against a model of the circuit |

I said earlier that the ATtiny would cut the part count by a third. It doesn't: the timing parts go, but input resistors, a reset pull-up, a fault LED and the programming header replace them. The difference between the two is behaviour, not size.

## Firmware outline

`m2_logic.h` holds all the decisions and touches no hardware, so the same file runs on the chip and in `test_host.c`. `m2_safety.c` is the pin and timer setup around it.

- Timer 0 gives a 1 ms tick. INT0 fires on each rising heartbeat edge.
- An edge counts as good if it arrives 4 to 30 ms after the previous one. Five good edges in a row make the heartbeat alive; one bad interval or a 30 ms gap resets the count.
- Enable goes high only when the heartbeat is alive, the loop reads closed, nothing is latched, and +5V_SAFE has read low for 20 ms with enable low.
- When enable drops, the code waits 10 ms, then starts a 3 s APPLY pulse unless the neutral switch is in neutral.
- The chip's own watchdog (120 ms) and brown-out detector (2.7 V fuse) are on.

Fuses: lfuse 0x62 (factory default, 1 MHz), hfuse 0xDD, efuse 0xFF.

## Pins

| Pin | Port | Signal |
|---|---|---|
| 1 | VCC | +5V |
| 2 | PB0 | Fault LED |
| 3 | PB1 | Heartbeat LED |
| 4 | RESET | ISP, 10 k pull-up |
| 5 | PB2 | HEARTBEAT in |
| 6 | PA7 | APPLY out |
| 7, 8, 9 | PA6, PA5, PA4 | ISP MOSI, MISO, SCK |
| 10 | PA3 | Enable out, to Q1 |
| 11 | PA2 | +5V_SAFE in |
| 12 | PA1 | LOOP_B in, through 10 k |
| 13 | PA0 | LOOP_C in, through 10 k |
| 14 | GND | |

## Unverified

- The firmware has never run on a chip. The desktop test exercises the decisions, not the timer, interrupt or pin setup.
- Interrupt priority: a heartbeat edge and a 1 ms tick landing together are handled one after the other; I have not measured the worst-case jitter this adds to the 4 ms and 30 ms limits.
- The 4 to 30 ms window assumes the Teensy toggles its pin every 5 ms. Change `HB_MIN_MS` and `HB_MAX_MS` if the drive loop runs at a different rate.
- Everything listed as unverified in the 74HCT123 README about the loop (PhotoMOS LED voltage, switch wetting current, F1 footprint) applies here too.
