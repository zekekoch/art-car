# Bench: tools, parts and how Zeke works

What is on the bench and the preferences that follow from it. This is the checked-in replacement for Claude's private memory: if a session learns something of this kind, it goes here, dated.

## Computers

- An iMac and a MacBook Air, both with a checkout at `~/dev/art-car`. Cloud sessions (Cowork, Duet) work on their own clone.
- **KiCad 10.0.8** is at `/Applications/KiCad/KiCad.app` on the Air (seen 20 November 2026).
- **KiCad 10.0.8** is at the same path on the iMac (checked 3 December 2026: `kicad-cli version` prints 10.0.8). It can run ERC: `kicad-cli sch erc` on the M3 rev B schematic reported 0 violations. `kicad-cli` is not on the `PATH`; call it by the full path below. The Python with `pcbnew` and the stock footprints are at the same paths as on the Air.
  - CLI: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`
  - Python with `pcbnew`: `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`
  - Stock footprints: `.../Contents/SharedSupport/footprints`
- **Cloud sessions had KiCad 7**, which cannot run ERC (2 December 2026). A board check that matters runs on a Mac.
  - Still KiCad 7.0.11 on 11 December 2026. It cannot open the KiCad 10 schematics, and has no `kicad-cli pcb drc`. M5 rev A was laid out there anyway: its `tools/build.sh` detects the version, takes the netlist straight from `make_sch.py --netlist`, and runs DRC through `pcbnew.WriteDRCReport` (`tools/drc7.py`). `check_gaps.py` and `make_bottom_labeled.py` do not run on it. pololu.com is blocked from cloud sessions: upload Pololu drawings.
- Zeke often has a project open in KiCad while the scripts regenerate it. Check `pgrep -lf eeschema` and `pgrep -lf pcbnew` first, and tell him to reopen without saving.
- Zeke's earlier boards were drawn in Eagle; spell out KiCad steps.

## Making boards

- **Mill:** an original Othermill upgraded to an Othermill Pro (Zeke, 3 December 2026), run from Bantam Tools software. End mills: 1/64" and 1/32".
- **Stock:** single-sided FR-1, blanks 4 x 5 in. Boards are single-sided wherever possible; "slightly double-sided" (wire links on the plain side) is acceptable.
- **A fresh end mill makes a much cleaner board** (Zeke, 15 December 2026, M5 rev B: "I upgraded my bit and the board is sooo much cleaner"). He replaced the 1/32" end mill with a fresh 1/32". Some of the rough gaps blamed on rev A's stair-step tracks may have been a worn end mill.
- **Bantam does not list `.drl` files.** Export the Excellon drill file as `.xln` and `.txt` (the build scripts do).
- **Measure the blank and enter that thickness in Bantam.** A board came out milled too deep (reported 1 December 2026). The likely cause: Bantam's material thickness was set to 1.40 mm and FR-1 is usually about 1.6 mm. If the stock is thicker than the setting, every cut goes deeper by the difference, which ruins traces and breaks 1/64" end mills. Measure with calipers before each job.
- **These are bottom-copper jobs.** M1 was milled mirrored once (23 November 2026). Compare the Bantam preview with `docs/assembly-bottom.pdf` before cutting.
- **Bantam Tools 1.2.3 crashed loading M5's copper Gerber while it held arcs** (Zeke, 11 December 2026). The crash report ends in an assert in `omc::CutManager::cut_arc`. The outline and drill files loaded; the copper alone crashed; the same routing with no arcs loaded. M4's copper has 64 arcs and loads, so it is some particular arc on M5, not found. M5's `tools/make_pcb.py` now writes each rounded corner as a chain of straight tracks about 0.25 mm long (`CORNER_ARCS=1` brings arcs back). If another board crashes Bantam on load, try `CORNER_R=0` first to see whether arcs are the cause.
- **Bantam also crashed on M5 rev B's copper, which has no arcs; rounded-rectangle pads were the cause** (Zeke, 15 December 2026). Same assert in `cut_arc`. The pads alone crashed it, and the board loaded once every rounded-rectangle surface-mount pad was a plain rectangle (`PAD_ROUND=1` in rev B's `tools/make_pcb.py` brings them back). Which pad was not found; the bisect is in rev B's README, Errata. If a board crashes Bantam on load: first a pads-only copper (delete the `D01` lines), then square pads, then `CORNER_R=0`. The crash report is in Console, Crash Reports, or `~/Library/Logs/DiagnosticReports/BantamTools*.ips`.
- **Open Gerbers in Bantam from a folder that holds only that board's files.** Bantam picks companion layers from the same folder by itself; from Downloads it took an unrelated `.txt` as a layer and reported "Unrecognized opcode on line 1" (11 December 2026).
- **Bantam settings for these boards** (screen of 4 December 2026, Bantam Tools 1.2.3): 1/32" and 1/64" flat end mills, trace depth 0.15 mm, trace clearance 0.50 mm (custom), material 1.60 mm.
- **The 1/64" end mill cuts a little narrower than Bantam assumes** (Zeke, 4 December 2026; not measured). Where Bantam's preview shows two cuts only just meeting, the board keeps a hairline of copper. In the preview it looks like a small wing on a pad and a bump on the track beside it, pointing at each other. These bridges are hard to see and slow to find. Look for wings in the preview before cutting; `control/pcb/tools/check_gaps.py` lists the places to look first (`control/pcb/CLAUDE.md`, Layout).
- **`check_gaps.py` measures the gaps itself** (29 December 2026). It used to read them out of a KiCad DRC report, which left some out: on the Outputs board it missed two real gaps and listed seven pads that have a narrower gap beside them. It needs no KiCad, so a cloud session and the Mac give the same list. On M4 it still lists the four places found before, R10 among them, and three more; boards checked earlier may list differently now.
- **The hairline bridges come from the 1/32" end mill** (Zeke's guess, confirmed in Bantam's preview on 4 December 2026). Bantam cuts with the 1/32" end mill wherever it fits and the 1/64" only where it does not. With both tools, M4's preview showed a wing on R10's pad and a bump on the +3V3_SENS track beside it, and the milled board had a bridge there. With "Use detail tool everywhere" ticked, the wing and bump are gone from the preview. With the box ticked M4's traces take 11 minutes against 7 min 35 s, and the 1/64" end mill does all the cutting, which is a lot of wear (Zeke). So the box stays unticked and the layout gives those gaps more room instead (`control/pcb/CLAUDE.md`, Layout). The place was a pad-to-track gap of 0.93 to 1.02 mm with no gap under 0.794 mm for 13 mm around, so the 1/32" cut it alone.
- **Check for bridges before power.** The mill left copper between a Teensy pin and its neighbour on M1 (3.3 V shorted to GND, 25 November 2026), and a link pad's solder bridged to SDA (3 December 2026).
- **Wire links** use premade breadboard jumpers (AUSTOR 560-piece kit, 24 AWG, U-shaped; 2, 5, 7, 10, 12, 15, 17, 20, 22, 25, 50, 75, 100 and 125 mm). Link holes sit a whole number of 0.1 in apart. Two wires in one hole need a 1.3 mm hole, not 0.9 mm.
- **Test points** are single 0.1 in header pins, capped after testing with a 1 x 1 jumper-wire (Dupont-style) housing so nothing can short one in service (Zeke, 15 December 2026). Molex SL housings are too large for this. Keystone test loops are not on hand. Header pins, socket strips and jumper wires are in stock; more header pins are to be ordered. Not yet tried: whether an empty 1 x 1 housing grips a pin without a crimp contact in it; a cut-off jumper-wire end does.
- **0 Ω jumpers on hand:** 2512, 2010 and 1210, 250 of each. M5 rev B uses two 2512 in place of wire links.
- **A soldered-in module does not come out of FR-1 in one piece.** M5 rev A's traces lifted while the Pololu driver was being desoldered (Zeke, 15 December 2026). Put modules on socket strips.
- **Surface-mount pads lift during rework too.** Three U1 pads (SOIC-14) came off M4 while its chip was being replaced, and were repaired with wire (Zeke, 31 December 2026: "the hand milled boards are a lot more fragile").
- **Programmer:** USBtinyISP, driven by the `avrdude` that ships with Arduino.
- **3D printer:** Bambu Lab, for scale models.
- **Labels:** DYMO LabelWriter 450 DUO; designs in `control/orders/labels/`.
  - It is two print queues on the iMac: `DYMO_LabelWriter_450_DUO_Tape` (1/2 in, 12 mm D1 tape) and `DYMO_LabelWriter_450_DUO_Label` (30347 labels, 1 x 1-1/2 in).
  - Tape command that printed upright and at true scale (Zeke, 3 December 2026; a 12 mm x 266 mm strip drawn by `make_part_labels.page()` at its default turn of 90): `lp -d DYMO_LabelWriter_450_DUO_Tape -o MediaType=12mm -o PageSize=Custom.<W>x<H> -o DymoContinuousPaper=1 -o scaling=100 file.pdf`, with W and H the PDF page in points (34 x the strip's length).
  - The tape queue's saved default is `MediaType=24mm`, so always pass `MediaType=12mm`.
  - Stick-on connector and pin labels for the boards go on the tape, not on the 30347 labels (Zeke, 3 December 2026). `scripts/make_connector_labels.py` draws them, into the board's `docs/connector-labels.pdf`.
  - Connector labels are one block per connector, sized to the back of its housing: name and reference on one line, pin names under it reading upward, pin 1 at the right because the label goes on the flat back of the housing (Zeke, 16 December 2026; the earlier separate name and pin pieces had no room on the newer boards). A 4-pin Molex SL housing is about 1/2 in wide and a 3-pin 3/8 in (Zeke's measurements), so a block is its pins plus 2 mm. The tape is 12 mm wide and the Duo prints 8.5 mm of that, which sets the block's height. The script warns when a name falls under 5 pt or a pin name under 4.5 pt: give the connector a shorter name in the board's `short` table or shorten the pin name. Only M5 rev B has been redrawn this way; M3 and M4 need their pin 1 ends recorded in the script first.

## Parts

- **What has been bought:** `control/orders/digikey-parts-owned.md` (sortable: `.csv`). It lists orders, not what is left after the boards built so far. Check it before choosing a part, and name what is not in it.
- **Microcontrollers on hand** (11 November 2026): Teensy 3.0, 3.1, 3.2, 3.5, 3.6 and 4.0, assorted ESP32 and Arduino-compatible boards. M1 carries a Teensy 4.1.
- **Connectors:** Molex SL (2.54 mm) for signals; WAGO 2601 lever blocks only where the wire gauge or current needs them. SL headers owned in quantity: 2, 3, 4 and 5 pin; 7, 8 and 10 pin were ordered on 24 November 2026. A 5 mm screw-terminal assortment (2, 3 and 4 pin) is also on hand.
- **Gamepad:** 8BitDo SN30 Pro USB (wired), its USB-A plug replaced by a Molex SL housing for the Teensy 4.1 USB host pads (5 December 2026). Wire colours and the map of its controls: `control/firmware/gamepad_map/README.md`.
- **Building Teensy sketches from the command line** (iMac, 5 December 2026): `arduino-cli` is inside the Arduino IDE, at `/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli`, not on the `PATH`. Board `teensy:avr:teensy41`; upload with `-p usb:<n> --protocol teensy`, the port as `arduino-cli board list` shows it.
- **Cytron MDD20A** (two channels; Zeke also has an MDD10A). The interim brake driver until M5 is built. From Cytron's datasheet rev 1.0, July 2020, read on 5 December 2026 from Zeke's Google Doc copy; the text only, its figures were not read:
  - Supply 6 to 30 V. Reversed supply polarity destroys it at once.
  - Inputs per channel: PWM, DIR and a signal GND. Low is 0.8 V or less, high is 1.5 V to 15 V, so the Teensy's 3.3 V drives it directly. PWM up to 20 kHz.
  - PWM low: both outputs low, the motor is braked, whatever DIR is. PWM high with DIR low: MxA high. PWM high with DIR high: MxB high.
  - 20 A continuous per channel. It limits current by itself, but only at about 60 A at room temperature, so it does not protect the brake linkage: keep the inline fuse.
  - It shuts down on low supply voltage (ERR LED). Test buttons run each channel at full speed in either direction.
  - Not stated in the text: whether PWM and DIR are pulled low on the board.
- **Passives:** 1206 where surface-mount, large enough to hand-solder. Swapping one part to through-hole to gain routing room is fine.
- **Ordering:** five of anything over $1; 25 or 50 of cheap passives; buy both through-hole and surface-mount where that makes sense.
- **Write capacitor values the way the bins are labelled:** 0.1 µF, not 100 nF, on populate drawings, BOMs and labels.

## CAN on the bench

- A CANable USB adapter on a D9 cable, with a D9 breakout on the Sevcon's CAN wires.
- With the cable plugged in, CAN High to CAN Low read 40 Ω (3 December 2026): the cable and adapter side carries two terminators. See `docs/vehicle-facts.md`.

## Drawings

- Zeke opens the generated SVGs in Adobe Illustrator. Illustrator ignores `paint-order`, so a text halo drawn that way hides the label (reported twice: 23 and 30 November 2026). Draw a halo as two `<text>` elements, the stroked copy first. Avoid CSS filters, `mix-blend-mode` and `<foreignObject>`.
- Populate drawings show the value in each position ("0.1 µF", "4.7 k"), with traces faint.
- Populate drawings show each part's real outline and pads, with pin 1 in red, as M1's do; a module on header pins gets its corner pin marked too (Zeke, 11 December 2026, on M5's first drawings, which had neither).

## Scanning and measuring

- 3D scans are made with Scaniverse. The raw `.ply` and `.zip` files stay out of git (`.gitignore`).
- Stance numbers (ride height, rake) come from a tape with the car off the jack, never from a scan. See the stance note in `docs/vehicle-facts.md`.
