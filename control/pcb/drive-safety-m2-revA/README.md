# Drive controller M2 Safety: ATtiny84 option

Rev A, 11 November 2026. Chosen on 11 November 2026 over `../drive-safety-m2-hct123` (74HCT123), which stays as the no-code fallback. Breadboard built and bench-tested (all nine steps pass); board laid out 1 December 2026, milled, soldered and tested on 2 December 2026.

- Schematic: `drive-safety-m2-revA.kicad_sch`, PDF in `docs/schematic.pdf` — rules check 0 errors, 27 nets; through-hole footprints throughout
- Firmware: `firmware/m2_safety.c` and `firmware/m2_logic.h` — compiles to 710 bytes for the ATtiny84A; 17 scenario checks pass on the desktop (`make -C firmware test`)
- Breadboard: `docs/breadboard.svg` and `docs/breadboard.md` — all 70 leads match the netlist

## Board

Laid out the same way as M1 Core: single-sided FR-1 for the Othermill, copper on the bottom, every part through-hole from the plain side, so the breadboard parts move straight over (ATtiny84A-PU in a DIP-14 socket, 1/4 W resistors at 10.16 mm, 5 mm LEDs, 100 nF disc capacitor, MF-R010 polyfuse). Same rules as M1: 0.4 mm clearance, 0.4 mm signal tracks, 0.8 mm GND and +5V. DRC with schematic parity: 0 violations, 0 unconnected (`docs/drc-report.txt`).

- **Size:** 92 x 80 mm, M3 holes in the corners.
- **Connectors:** all five are Molex SL vertical headers, 2.54 mm pitch (171971 series, the same family as M1's J10), pin 1 on the square pad. Nothing here needs a lever block: the loop is fused at 100 mA by F1 and the rest is LED and logic current, against 3 A for an SL contact. J40 (from M1, 5 pin) is on the left, J9 (e-stop, 2 pin) at the top, J7 (neutral switch, 3 pin) at the bottom, J41 (M3, 2 pin) and J42 (M5, 3 pin) on the right. J40 is pin for pin with M1's J10, so that cable is straight through.
- **LEDs:** D5 fault, D2 heartbeat and D4 apply sit in a row below U1. D1 loop and D3 safe sit at the top right, next to the parts that drive them.
- **Routing:** by hand, in `tools/routes.txt`; part positions are in `tools/placement.py`. Resistors double as bridges: tracks run between their pads. HEARTBEAT reaches pin 5 along the gap between U1's two pin rows.
- **Wire links:** 10, purple in `docs/populate-top.svg`, fitted first from the plain side. Seven are straight kit jumpers. Three are hand-cut insulated wire: LOOP_B from J7 up to R6 (about 71 mm, bent), GND from the left GND track down to the LED cathodes (35.5 mm, straight), and ISP_MOSI around the south of J43 (18 mm, bent). Some crossings can't be avoided on one copper layer: M1's pin order puts GND between HEARTBEAT and +5V, and the two loop connectors each need the other's LOOP_B.

| Files | What |
|---|---|
| `drive-safety-m2-revA.kicad_pcb` | Board |
| `drive_safety.pretty/` | Footprints with enlarged pads for an unplated board (`tools/make_fp.py`) |
| `fab/` | Bottom copper and outline Gerbers, Excellon drill (`.xln` and `.txt`) for Bantam |
| `docs/populate-top.svg` | Placement and wire-link sheet for soldering |
| `docs/assembly-top.pdf`, `docs/board.svg` | Assembly drawing and the board, top view |
| `docs/board-bottom-labeled.svg` | The copper side seen from below, with every track, part and connector pin named, for probing. Made by `../tools/make_bottom_labeled.py` from the board and `tools/bottom_labels.json` |
| `docs/assembly-bottom.pdf` | Bare copper as seen from the copper side, to compare with the Bantam preview |

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` regenerates the footprints, schematic, board, DRC report and exports. It overwrites the board, so edit `tools/placement.py` and `tools/routes.txt` rather than the board in KiCad, or stop using the script.

**Before milling:** print `docs/assembly-top.pdf` at 100 % and lay the parts on it. The enlarged pads haven't been checked against physical parts.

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

## Test log

Newest first. A result without a reading was reported as a pass and not written down at the time.

- **3 December 2026, with M1 and M3 rev B.** Heartbeat from M3's bench sketch on M1's Teensy, wire links on J9 (e-stop) and J7 (neutral switch). Passed, as reported, by LEDs, contact continuity and the sketch's SAFE_OK and NEUTRAL readout: M3's contacts close only with the loop closed and the heartbeat running; pulling the e-stop link opens them with a 3 s brake apply and refitting it re-enables with no fault; neutral opens them with no apply; stopping the heartbeat opens them and latches the fault LED until the e-stop link is cycled. +5V_SAFE read 4.74 V at M3's J62 with three PhotoMOS channels on. Full account: `../drive-sevcon-m3-revB/README.md`, Bench test.
- **2 December 2026, the soldered board.** Milled, soldered and tested against the procedure on `plan/control/m2-safety.html`; passed, as reported.
- **November 2026, on the breadboard.** All nine bench steps pass.

Worth knowing at the bench: uploading a sketch to the Teensy stops the heartbeat, so M2 comes back latched (steady red). Cycle the e-stop link to clear it. A heartbeat made in the Teensy's main loop was rejected intermittently; make it from a timer.

## Errata

- **The cable from Core's Safety connector (J10) to J40 flips over (Zeke, 4 December 2026).** J40 runs down M2's left edge with pin 1 at the top; J10 runs along M1's bottom edge with pin 1 at the left, so with the connectors facing, a 1:1 cable has to turn over. It is one keyed 5-pin housing at each end, so a 1:1 cable can only go in the right way: the twist is untidy, not a wiring fault. This cable ran M2 with M1 in the system test of 3 December 2026. To check one before power: beep J10 to J40 pin 3 to pin 3 (GND) and pin 4 to pin 4 (+5V).

## Unverified

- ~~The firmware has never run on a chip.~~ It runs on the built board (2 December 2026). The desktop test exercises the decisions, not the timer, interrupt or pin setup.
- Interrupt priority: a heartbeat edge and a 1 ms tick landing together are handled one after the other; I have not measured the worst-case jitter this adds to the 4 ms and 30 ms limits.
- The 4 to 30 ms window assumes the Teensy toggles its pin every 5 ms. Change `HB_MIN_MS` and `HB_MAX_MS` if the drive loop runs at a different rate.
- Everything listed as unverified in the 74HCT123 README about the loop (PhotoMOS LED voltage, switch wetting current, F1 footprint) applies here too.

## Next rev

Agreed with Zeke on 1 December 2026 for the next revision. Plan only: the schematic, board and firmware above are unchanged. The M3 half of section 1 (the 74HCT08 and its resistors) is now drawn in `../drive-sevcon-m3-revB`; its J62 expects LOOP_C and an OK output from this board, with an assumed pin order.

**Candidate chip: ATtiny1614 (SOIC-14).** It has a hardware USART for section 2, a factory-calibrated internal oscillator (about ±2 %, which settles the serial clock problem below) and single-pin UPDI programming in place of the 6-pin ISP header. Zeke is fine with SOIC parts as long as they mill cleanly; check the SOIC pads on the Othermill before committing. It is a different AVR family, so the firmware's pin and timer setup in `m2_safety.c` needs porting; `m2_logic.h` should carry over.

### 1. One 74HCT08 on M3 replaces Q1, Q2 and the ULN2003

Today M2 switches +5V_SAFE with Q1 (2N3904) and Q2 (2N3906) plus R7 to R10, and the M3 PhotoMOS board drives its LEDs through a ULN2003. Next rev, one 74HCT08 (quad AND, DIP-14) on M3 does both jobs:

- It runs from the loop-gated 5 V (LOOP_C, after the neutral switch and e-stop), so the PhotoMOS LED current still flows through both switches and opening either still cuts it with no chip involved.
- Each gate ANDs one Teensy pin (FWD, REV, FS1) with the ATtiny's OK signal and sources its PhotoMOS LED directly through its resistor. Inputs are active-high.
- The fourth gate is spare (SPARE channel, or a status output).

Catches to design for:

- **Back-powering.** An unpowered CMOS chip can be powered through its inputs from the Teensy and the ATtiny, which could hold an output up with the loop open. Put about 10 k in series on each input, or use a part with power-off (Ioff) protection, and check on the bench that every output stays low with the loop open and all inputs high.
- **Output sag.** An HCT output drops under a few mA of load. Recalculate the 390 ohm LED resistors from the datasheet's VOH at the actual current so each AQW210EHA still gets at least Panasonic's 5 mA minimum.
- **OK defaults low.** Pull the OK input down on M3, at the gate, so a floating ATtiny pin in reset, an unprogrammed chip or a broken OK wire all read as off.
- **Self-check.** With Q2 gone the ATtiny can't read +5V_SAFE back. Decide what it checks instead, for example the gate outputs, or the OK line at the M3 end.
- **Indicator LEDs.** The ULN2003's per-channel indicator LEDs go with it. Drop them, or hang them off the gate outputs and count their current.

### 2. One-way serial status line to the Teensy

SAFE_OK and NEUTRAL can't tell the Teensy why it was shut off. Add a status line:

- ATtiny TX to a Teensy hardware serial RX, one-way only, through about 1 k in series, so nothing the Teensy does can affect M2.
- J40 is full at 5 pins, so it becomes 6 (and M1's J10 with it). If the fault and heartbeat LEDs go (section 3), PB0 or PB1 frees up for TX; otherwise TX shares an ISP pin.
- Slow baud, for example 9600. Send a status byte a few times a second with bits for: e-stop open, loop broken, heartbeat fault, latched, and Q2 or self-check fault. If the bytes stop, the Teensy treats M2 as faulted.
- **Clock accuracy.** The ATtiny84's internal oscillator is only about ±10 % uncalibrated; async serial needs roughly ±3 %. The ATtiny1614 above fixes this. If the ATtiny84 stays, calibrate OSCCAL per chip, or have the Teensy measure the bit time from a sync pattern.
- The Teensy shows the status on the dashboard UI.

### 3. Remove most of M2's LEDs

In the car the board won't be reachable, so state goes to the Teensy and the dashboard instead. Drop D1 loop, D3 safe, D4 apply and D5 fault with their 1 k resistors. Keep one LED, power or heartbeat, for bench work when the serial line itself is the problem.

D1 runs from LOOP_C and D3 from +5V_SAFE, so removing them takes about 6 mA off the loop. Most of the roughly 40 mA on the safe rail today is on the M3 PhotoMOS board (its LEDs and per-channel indicators), which section 1 changes.

### 4. Turn J40 to match Core's Safety connector (J10)

Run J40 up M2's left edge with pin 1 at the bottom, as M3 rev B's M1 connector (J60) does. Turned a quarter-turn clockwise, M2 then sits below M1 the same way as M3 and takes a straight 1:1 cable (`control/pcb/CLAUDE.md`, Parts and connectors). If section 2 makes J40 six pins, M1's J10 changes with it; keep the two in the same order.
