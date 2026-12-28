# All-in-one drive board: what to decide before laying it out

Planning notes of 19 December 2026, asked by Zeke while M5 rev B waits for bring-up: would M1 to M5 fit on one Othermill blank, and what should change while the boards are combined. Nothing here is drawn or laid out. It extends `four-boards-size-estimate.md` (5 December 2026), which covered M1 to M4 only.

## 1. One blank or two: two

| Board | Outline today | Pad area of its parts | Parts' share |
|---|---|---|---|
| M1 Core rev A | 110 x 92 mm | 1,895 mm² | 19 % |
| M2 Safety, surface-mount layout | 58 x 47 mm | 429 mm² | 16 % |
| M3 Sevcon rev B | 65 x 80 mm | 907 mm² | 17 % |
| M4 Steering rev A | 70 x 58 mm | 347 mm² | 9 % |
| M5 Brake rev B | 54 x 66 mm | about 1,180 mm² | 33 % (its README) |
| Total | 25,670 mm² | about 4,750 mm² | |

Outlines are read from each board's Edge.Cuts; the pad areas of M1 to M4 are the `board_fill.py` readings in `four-boards-size-estimate.md`, and M5's is its README's 33 % of 54 x 66 mm.

Combining all five removes the connectors between them: M1's Safety (J10), Sevcon (J11), Steering (J12), Brake (J13) and Brake power (J15) connectors, their mates on M2 to M5, and M2's links to M3 and M5. That is about 4,150 mm² of parts left.

- **A 4 x 5 in blank** is 101.6 x 127 mm; with 2 mm off each edge about 12,000 mm². The parts would cover 35 % of it.
- **The Othermill's whole bed** is 5.5 x 4.5 in, 140 x 114 mm ([Santa Clara University's maker lab page](https://scu.edu/engineering/makerlab/tools--equipment/othermill-cnc)). A blank cut to that from a larger sheet, less the same margins, is about 15,000 mm²: 28 %.
- **The densest board built so far** is M5 rev B at 33 %, and it is small and has few crossings. M1 is 19 %, M3 17 %, and M2's surface-mount layout would not route at 20 %. A board five times M5's size, with M3's 4 mm isolation gap and every module's signals crossing to the Teensy, will route at nearer 20 to 25 %.

So one board needs 16,600 to 20,800 mm², more than the bed. Even if it fitted, one mill fault or one lifted trace (M5 rev A) would scrap all five functions at once.

**Two boards, split by what they do:**

| Board | Holds | Parts | At 22 to 25 % needs | Fits a 4 x 5 blank? |
|---|---|---|---|---|
| Logic | M1 Core and M2 Safety | about 2,250 mm² | 9,000 to 10,200 mm² | yes, with a little room |
| Outputs | M3 Sevcon, M4 Steering, M5 Brake | about 2,430 mm² | 9,700 to 11,000 mm² | yes |

The Outputs board keeps M3's isolation gap on one side and the brake's 1.4 mm current tracks on the other. Between the two boards run the Teensy's Sevcon, steering and brake signals (about 25 today, fewer once the repeated +5V and +3V3_SENS pins are merged), M2's two links, and the brake supply.

The other split, M4 moved onto the Logic board, cuts the link to about 20 signals but puts about 2,670 mm² of parts on the Logic board, about 12,100 mm² at 22 %: over a 4 x 5 blank's usable area. Not recommended unless the surface-mount swaps below save more than expected.

What this still guesses: the 2 mm margin (measure what Bantam and the bracket need), and the routing density, which only a layout settles.

## 2. Replacing the WAGO lever blocks with a keyed connector

The WAGO 2601 blocks are on Power in (M1 J1), To Brake power (M1 J15), From Core power (M5 J32) and To actuator motor (M5 J33). Combining the boards removes J15 and J32, or makes them the brake supply link between the two boards. The others carry 16 AWG.

**Recommended: Molex Mini-Fit Jr. (4.2 mm).** Polarised housing, positive latch, through-hole vertical headers, 16 to 24 AWG, up to 13 A a circuit with 16 AWG and the high-current terminals ([Molex Mini-Fit family](https://www.molex.com/en-us/products/connectors/wire-to-board-connectors/mini-fit-connectors)). Like SL it has wire-to-wire housings too, so a cable can be extended or daisy-chained with the same parts. 4.2 mm pitch is easy to mill. The 2 and 4 circuit housings are two rows; on a single-sided board each row's tracks leave on its own side, so that routes.

- Crimping 16 AWG needs a tool for 4.2 mm open-barrel terminals; the IWISS IWS-2820M Zeke has is, by its name, a 28 to 20 AWG tool. Not checked which die fits.
- Not checked: DigiKey stock, part numbers. Pick them when the board is drawn and add the tool to `docs/bench.md` once bought.

**Alternative with no crimping: WAGO picoMAX 5.0.** A pluggable WAGO with push-in plugs and a PCB header, latching, rated to 16 A and 20 g vibration wire-to-board ([WAGO picoMAX](https://www.wago.com/mx-en/mx-products/mx-electrical-interconnections/mx-pluggable-connectors/mx-picomax)). Whether it can be keyed against a wrong plug of the same size was not found; check before choosing it.

Either way, a power connector that cannot go in backwards matters here: a reversed supply destroys the Cytron MDD20A at once (`docs/bench.md`), and the Pololu G2 is the same kind of part.

## 3. Surface-mount swaps that make the board smaller

On these boards surface-mount parts go on the copper side (the bottom). That decides some of the answers: anything that has to be seen, reached or plugged in from the top stays through-hole.

| Part today | Where | Swap | Why |
|---|---|---|---|
| 1N5817, DO-41 at 10.16 mm | M1 | SS14, SMA | saves the longest diode footprint |
| MBR1045, two TO-220 | M1 | 10 A 45 V Schottky in TO-277A or D-PAK (for example Vishay's V10P45 family) | big saving; check the current each one carries first, since FR-1 copper sinks heat worse than a TO-220 in air |
| 2N3904, 2N3906, TO-92 | M1, M2 | MMBT3904, MMBT3906, SOT-23 | |
| MCP1700-3302E/TO, TO-92 | M1 | MCP1700T-3302E/TT, SOT-23 | same chip |
| Polyfuses, radial 5 mm | M1, M2, M4 | 1812 PTC (Bourns MF-MSMF series, 0.5 A and 0.1 A holds) | check the hold and trip currents against the radial parts |
| ULN2003A, DIP-16 | M3 | ULN2003ADR, SOIC-16 | the largest single saving on M3 |
| 10 µF 16 V radial | M3 | 10 µF 16 V 1206 ceramic | M1 already uses one |
| 1N4148, two DO-35 | M5 | 1N4148W, SOD-123 | M5 rev B's D1 and D2 are at 10.16 and 20.32 mm |
| MCP4725 breakout on six holes | M3 | bare MCP4725 (section 4) | |
| ISO1050 footprint (U3) | M3 | **leave it off the new board** | it must never be fitted (`docs/vehicle-facts.md`); dropping the footprint removes the temptation and the area |

Against `control/orders/digikey-parts-owned.md`: ULN2003ADR is owned (10, ordered 24 November 2026). None of the other swaps is: SS14, MMBT3904, MMBT3906, MCP1700T-3302E/TT, the 1812 PTCs, 1N4148W, the TO-277A Schottky and the bare MCP4725 would all be new orders, as would Mini-Fit Jr. or picoMAX parts.

**Keep through-hole:**

- **LEDs.** A 1206 LED on the copper side shines at the mounting plate. Keep 3 mm LEDs, or use reverse-mount 1206 LEDs that shine through a hole.
- **The 470 µF 50 V electrolytics.** Heavy; on the bottom side a surface-mount can is held only by its pads, in vibration.
- **Connectors, test pins, the CAN termination and ISP headers, and the Teensy and Pololu sockets.** All are used from the top, and connectors take cable strain.
- **TSR 1-2450 and NME0509SC.** Modules; no smaller drop-in was looked for.
- **LP2950-5.0, TO-92.** It sets the DAC's reference; a TO-92 is already small, so swapping it saves little for a change in accuracy.

`control/pcb/CLAUDE.md` (Sizing) says never to move to a smaller part to save space. These swaps keep 1206 as the smallest passive and SOT-23 or SOD-123 as the smallest active part, all hand-solderable. If Zeke agrees, that rule needs a line saying so, and a row on `project.html`.

## 4. The DAC without the breakout: yes, the bare MCP4725, or no DAC

The MCP4725 itself comes in SOT-23-6: MCP4725A0T-E/CH, about $2 in single quantity on DigiKey with tens of thousands in stock (DigiKey Canada, 19 December 2026). It needs only what the breakout adds: a 0.1 µF and a 10 µF capacitor at VDD, pull-ups on SDA and SCL (M3's R2 and R3 already are, on the isolated side), and A0 tied low.

- **Address.** The A0 part (address bits 00) answers at 0x60 with A0 low, as the SparkFun breakout on the built M3 does today. Adafruit 935 uses the A2 part, at 0x62. Check this against the datasheet when the footprint is drawn.
- **Milling.** SOT-23-6 has 0.95 mm pitch, finer than any part milled so far (SOIC, 1.27 mm). With the library's 0.6 mm pads the gap between them is 0.35 mm, narrower than the 1/64" end mill (0.40 mm), so Bantam would leave them joined. Draw the pads 0.5 mm wide (0.45 mm gap), and mill a test coupon of the footprint first, as was done for M5's Bantam tests.
- **Fallback if the coupon fails:** an I2C DAC in SOIC-8, for example the MAX517 (8 bit; [DigiKey listing](https://www.digikey.ca/en/products/detail/analog-devices-inc-maxim-integrated/MAX517ACSA/1779900)). 8 bits at a 5 V reference is about 20 mV a step, about 48 steps between today's 0.50 V idle and 1.44 V full throttle. Check it is still an active part, and that its pinout and I2C protocol suit the drive firmware.
- The EEPROM behaviour is the bare chip's, not the breakout's: it will still wake at whatever code is stored until 0 is written (M3 rev B README).

### Or no DAC at all: PWM across the gap

Added 19 December 2026, after Zeke asked what the MCP4725 does that the Teensy or ATtiny cannot. It makes the throttle voltage on the B− side, which the throttle input (Sevcon pin 19) is referenced to; neither the Teensy 4.1 nor the ATtiny84A has a true DAC anyway. The other way to do that: the Teensy sends PWM, one digital isolator channel carries it across, and a two-stage RC filter on the B− side turns it into DC whose top is the isolated 5 V (U2).

- **It fails to zero.** The MCP4725 holds its last code if the Teensy or the I2C dies (M3 rev B held 2.5 V with the e-stop link pulled) and wakes at its EEPROM code. Filtered PWM falls to 0 V within milliseconds of the pulses stopping, at power-up and on a crash.
- **Speed.** Teensy 4.1 PWM at about 36.6 kHz has 12-bit resolution (PJRC's table; check). Ripple worst near today's full throttle, about 29 % duty, is about 2.5 V peak at the PWM frequency; two RC stages at about 1.6 kHz each cut that to about 5 mV, 0.5 % of the 0.50 to 1.44 V span. Each stage's time constant is then 0.1 ms, and a step settles in under 1 ms. A filter ten times slower still settles in about 10 ms. The Sevcon's own throttle ramps and a driver's reaction (about 200 ms) are far slower, so nobody would notice.
- **Costs.** The ISO1540 is replaced by, or joined by, an isolator with a one-way channel; an optocoupler such as a PC817 is too slow for clean 36 kHz edges, so it has to be a digital isolator. The filter's output resistance must be small against Sevcon pin 19's input resistance, still unmeasured (M3 rev A README, Unverified), or the filter needs an op-amp buffer.

## 5. Double-sided: not needed

Use 0 Ω jumpers first: 2512, 2010 and 1210 are on hand, 250 of each, and two or three 0.4 mm tracks pass under a 2512 (`control/pcb/CLAUDE.md`). M5 rev B needed two at 33 % density with no wire links.

A second copper side with hand vias (a wire pushed through and soldered both sides) would work electrically, but:

- a top-side track can only end on a pad that can be soldered from the top, which rules out everything under the Teensy and Pololu socket strips and the SL header bodies;
- it needs double-sided FR-1, flip alignment in Bantam, and a second milling pass per board;
- each hand via is one more joint in vibration.

Go double-sided only if the layout of either board needs more than about ten crossings that a 0 Ω jumper cannot take.

## 6. Denser or surface-mount signal connectors: no, keep SL through-hole

- **Combining the boards removes most of the many-pin connectors.** M1's 8, 10 and 7 pin module connectors become tracks. What is left off the boards is 2 to 7 pins each (Sevcon switches, Sevcon throttle and CAN, CL86T, the two pots, e-stop, neutral, control box), where SL's size is not the problem.
- **Surface-mount connectors are a poor fit here.** On these boards they would sit on the copper side, under the board, facing the mounting plate. FR-1's copper bond is weak (M5 rev A's traces lifted under a soldering iron), and a connector takes the cable's strain and the car's vibration through its pads alone.
- **Finer pitches do not mill reliably.** At 1.25 mm (JST GH, Molex PicoBlade) and below, the pad gaps are near or under the 1/64" end mill, and Bantam's 0.50 mm trace clearance setting.

The one many-pin cable left is the link between the Logic and Outputs boards, about 20 to 25 signals. Two choices:

- **SL, as today**, split across two or three housings. Proven on the car, crimped with the tools Zeke has.
- **One shrouded 2 x 13 box header with latching ejectors and an IDC ribbon.** (Superseded 28 December 2026: M4 moved to the Logic board and a plain 2 x 8 box header with 16 conductors; see `drive-two-board/README.md`.) Keyed, latched, no crimping, and the two rows route on one side if each row's tracks leave on its own side. A ribbon must be clamped down near each end against vibration.

The sealed ports on the control box's wall (Deutsch DT, from the connector research of 11 November 2026) are outside this question.

## Decisions (Zeke, 18 December 2026)

1. Two boards, Logic (M1 and M2) and Outputs (M3, M4 and M5): yes.
2. Mini-Fit Jr. for the power and motor connectors.
3. SOT-23 and SOD-123 allowed, as long as the 1/64" end mill can cut them. Checked against KiCad's footprints: SOT-23 with three pins leaves about 1.3 mm between pins 1 and 2, SOD-123 about 2.4 mm, a SOIC 0.67 mm; all clear the 0.40 mm tool. SOT-23-5 and -6 leave 0.35 mm and need a coupon first; with the MCP4725 gone, nothing planned uses them.
4. Throttle: filtered PWM across a digital isolator.
5. The link between the boards: a latched IDC ribbon, chosen with a question mark; revisit when the link's pin list is drawn.

Each is a row in the Decisions table on `project.html`; 3 and 2 are also in `control/pcb/CLAUDE.md`.

## Next steps

- Choose the digital isolator (one forward channel for the PWM; the I2C isolator goes, since nothing else on M3 uses I2C), in SOIC-8, and check it against `control/orders/digikey-parts-owned.md`.
- Measure the Sevcon's throttle input resistance (Sevcon pin 19 to B−, key off) to size the filter and decide on a buffer.
- Pick the Mini-Fit Jr. headers, housings, terminals and a 16 AWG crimper.
- Write the pin list for the 2 × 13 link.
