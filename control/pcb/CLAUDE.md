# Drive controller boards: rules for this folder

Read `docs/status.md` for which folder is the current revision of each module before reviewing or changing a board. A folder name alone has misled a session before (2 December 2026: the rev A M3 folder, then named `drive-sevcon-m3`, was reviewed when the one-board rev B was current). Folders now carry their revision; a new revision gets a new folder.

## Parts and connectors

- Check `control/orders/digikey-parts-owned.md` before choosing a part. Say which parts are not in it.
- Molex SL (2.54 mm) for signal connectors. WAGO 2601 lever blocks only where wire gauge or current needs them, on the boards built so far; the next boards use Molex Mini-Fit Jr. (4.2 mm) there instead, so a supply cannot go on backwards (decision of 18 December 2026).
- A connector has exactly as many pins as wires that leave it: no unconnected position, no duplicate of a net as a spare. The boards are built by hand and every connector is crimped by hand, so a cable should be one multi-conductor wire that fills its housing, with no skipped position or loose strand. Where there is a choice, take the one that is simpler to build and to cable (Zeke, 5 December 2026; M3 rev B's J63 pin 4 and J64 pin 3 are the examples). The exception is a pin header that brings out a processor's unused pins for later additions, which Zeke asked for on the Logic board (28 December 2026).
- 1206 for surface-mount passives. DIP or through-hole where Zeke has the part or routing needs the room.
- Surface-mount actives: SOIC (1.27 mm), SOT-23 with three pins and SOD-123 are allowed (decision of 18 December 2026). SOT-23-5 and SOT-23-6 (0.95 mm pitch, 0.35 mm between the library's pads) are under the 1/64" end mill's 0.40 mm and need a milled test coupon before a board uses one. LEDs stay through-hole: on the copper side they would face the mounting plate.
- Write values as his bins have them: 0.1 µF, not 100 nF.
- A module's connector to Core runs the same way as its partner on Core, so a flat 1:1 cable between them neither crosses nor twists. Core's module connectors sit on M1's bottom edge with pin 1 at the left. M3 rev B gets it right: its M1 connector (J60) runs up M3's left edge with pin 1 at the bottom, so M3 turned a quarter-turn clockwise sits below M1 with a straight cable. M2 rev A (J40) and M4 rev A (J20) run down the left edge with pin 1 at the top instead, so their cables flip over, and M4's two 5-pin halves also cross (Zeke, 4 December 2026). Do it M3's way, and before laying out a module write down where it sits relative to M1 and check the cable path as well as the pin order.
- Every cable connector sits on a board edge with its latch side facing out (for SL and Mini-Fit Jr. footprints, the footprint's +y side), so seen from outside the board pin 1 is at the left end on every edge. Group connectors on an edge by where their cables go (Zeke, 28 December 2026, after the first two-board placement had connectors inside the board facing different ways). A board-to-board link is the exception: its two headers share one orientation so a flat cable runs straight.
- Describe a board from its current README and files. M1 is mostly surface-mount with some through-hole; do not call the boards all through-hole.

## Layout

These are the rules for laying out any board here, in the order the work happens. Most come from Zeke's reviews; the date says which. They are for single-sided FR-1 milled on an Othermill (`docs/bench.md`).

In short:

1. Fewer connections before better routing. Change the circuit split, the pin order or the placement before adding a crossing.
2. A board should look deliberate. Everything lines up with something: connectors with the edge, small parts with the pin they serve, tracks with the grid and with each other.
3. Any irregularity has a reason that can be said in one line and is written in the README. Without one, it is a mistake to fix.
4. When rules pull against each other, this is the order: the circuit is right and safe, the mill can cut it, Zeke can solder and cable it by hand, it looks regular, it is small.

### Limits

| What | Limit |
|---|---|
| Clearance, and narrowest track | 0.4 mm |
| Signal track | 0.4 mm |
| Logic ground | 0.6 mm; 0.4 mm on a branch to low-current parts |
| 5 V supply | 0.8 mm |
| Motor and battery current | worked out from the current, with the sum in the README. 1.4 mm in 35 µm copper is calculated to rise about 10 °C at 3 A, 20 °C at 4 A and 40 °C at 5.6 A (IPC-2221, outer layer) |
| Track past another net's pad in open board | 1.3 mm or more |
| Pads of two parts on different nets | 1.5 mm or more |
| Isolation gap | 4 mm |
| Wire-link hole | 1 mm from a surface-mount pad, 0.8 mm from another net's track |

### 1. Split and connect

- With more than one board, choose the split that gives the fewest wires between them, and put each circuit on the side where most of its wires go. The first two-board design had a ribbon Zeke called massive; regrouping the circuits brought it to 16 pins (28 December 2026).
- Keep the higher voltage off the processor's board. The 5 V converter sits by the power input and only 5 V crosses (Zeke, 28 December 2026).
- Boards that plug together have the same height along the shared edge, that edge is straight, and the two headers sit at the same place on it with the same orientation, so the cable runs straight (Zeke, 28 December 2026).
- Choose the link's pin order, the processor's pins and the buffer gates so tracks leave in the order they arrive. This is the cheapest way to remove a crossing. Agree the order with whoever is laying out the other board before routing it.
- Choose a cable connector's pin order the same way, before anything is wired to it, so its tracks run straight to the parts they serve. On the Outputs board this straightened all four tracks of Sevcon switches (J363). Where the connector mates with something already built, that order stands.

### 2. Sizing

Work out the outline before placing anything, and write the sum in the board's README (Zeke, 4 December 2026: M4 rev A was 70 x 58 mm with its parts on 9 % of it, because the outline was typed in by feel).

1. **Edges.** Add up the connector lengths on each edge. That sets the shortest each side can be.
2. **Area.** Add up the parts' pad areas and divide by 0.25. M1 (19 %) and M3 rev B (17 %) were built without trouble at less than that.
3. **Overheads.** Mounting holes, the 4 mm isolation gap where the board has one, and room for the wire links the schematic is expected to need.
4. **Start at that outline and grow only if needed.** Place and route at the size from steps 1 to 3. If it will not route there without an extra wire link or a cramped joint, add a few millimetres to the side that is short and try again. Do not start large and trim.
5. **Spacing.** A part sits beside the part it connects to. The gap between two parts is as wide as the tracks that pass between them need and no wider. Pads of two parts on different nets are at least 1.5 mm apart, copper edge to copper edge, so they can be soldered by hand (Zeke, 4 December 2026); pads on the same net may be closer.
6. **Check.** Run `tools/board_fill.py` on the routed board (KiCad's Python). It warns when:
   - the parts' share of the board is under 15 % (empty margins; it prints each side's);
   - the parts' share inside their own extent is under 20 % (parts spread out; M1 is 25 %, M3 rev B 23 %, M4 rev A 13 %);
   - two parts' pads on different nets are closer than 1.5 mm.

   Pull in a side that is empty and close up a gap that carries no tracks.

This is "do not waste board", not "make it as small as it will go". Never add a wire link, move to a smaller part than the list under Parts and connectors allows, crowd a hand-soldered joint or hide a label to save space. A warning is fine if the board's README says why. The boards built before this rule (M1, M2, M3 rev B) have pairs under 1.5 mm and are not to be changed for it.

### 3. Place

- Connectors first. Cable connectors go on the edges, latch side out, all square to the edge and in one line along it, next to the parts they serve and grouped by where their cables go (Parts and connectors, above).
- Then the big chips, then the small parts, each beside the part it connects to.
- **A small part sits in line with the pad it connects to**, so its track is one straight run. Resistors and capacitors a millimetre or two to the side of their Teensy pins gave a row of wavy tracks (Zeke, 28 December 2026).
- **Rows are even.** Parts that do the same job share a line, an orientation and one spacing. Where pins are 2.54 mm apart, two rows staggered by 5.4 mm keep 1206 pads 1.5 mm from each other. Without room for two rows, use one row at an even pitch (3.3 mm for 1206) with one short bend each: solderable spacing comes before straightness (Zeke, 28 December 2026).
- A processor module with unused pins: ask Zeke whether to bring them out to a header beside it for later additions, and say what it would cost in board size and crossings. The Logic board has one, Spare Teensy pins (J21), with 3.3 V and ground on it (Zeke, 28 December 2026). List in the README which pins could not be brought out.
- **Test points.** A board gets a test pin for each thing Zeke has to clip onto with the cables plugged in: logic ground, each supply rail, and any input he jumpers or output he meters during bring-up (on a motor board: the supply and both outputs). Each is one 0.1 in header pin on the top side (2.0 mm pad, 1.0 mm hole), not a row, with a 2.6 mm square kept clear of other top-side parts for a 1 x 1 jumper-wire housing as a cap. A point probed once and never again needs none, nor does a module's own tall pin. List them in the README (Test pins) and use them in the Bring-up steps (Zeke, 15 December 2026, M5 rev B).

### 4. Route

- Tracks run horizontally, vertically or at 45°, with few bends. The Logic board's first routing, pulled tight at any angle, looked "jagged" and "kind of random" (Zeke, 28 December 2026). A router that counts only length and wire links does this; `drive-logic-revA/tools/tidy_routes.sh` lays a finished routing again with a price on bends, jogs and slanted links.
- Tracks that run together bend together and keep one spacing.
- No stair-step jogs in a track: one bend, one smooth corner. Runs of short jogs and bumps at corner ends leave the gap beside them milled rough (M5 rev A, Zeke, 11 December 2026). M5 rev B's `make_pcb.py` straightens runs of short jogs before it rounds corners; copy that pass into a new board's generator.
- Rounded corners, no 90° angles. M5 draws them as chains of short straight tracks, not arcs, because Bantam crashed on its arcs (`docs/bench.md`, Mill); do the same on a new board.
- Each net is one tree: a branch joins the copper its net already has. No two tracks of one net side by side.
- The isolation gap between logic and battery zones is a 4 mm margin. It may bend around parts as long as the width holds.

### 5. Track widths

- One width for one job, from the table above. Motor and battery current keeps one width from the connector to the driver and back. A net does not change width by accident of where there was room.
- **A supply or ground track never goes thin and then wide again.** The Logic board's 5 V did, beside JP1, and it was a mistake (Zeke, 28 December 2026). Make room by moving the pad or the neighbouring track.
- **Every change of width is intentional** (Zeke, 28 December 2026). The one good reason is a branch to low-current parts that has to pass between pads. It changes at a pad or where the branch leaves the main track, and stays thin to its end. List each one in the README with what it feeds.
- Widening tracks after routing, wherever there happens to be room, is what makes them neck. Route supply and ground at their full width, or widen a whole run or none of it.

### 6. Crossings

- Try in this order: change a pin, gate or link order; straddle the track with a resistor that is there anyway; a 0 Ω resistor on the copper side; a wire link last. Zeke asked for the Logic board's wire links to be replaced with 0 Ω resistors, and all twelve went (28 December 2026).
- At 0.8 mm pitch a 2512 spans up to five 0.4 mm tracks, a 2010 three and a 1210 one. Name it JPn and list it in `not_connectors` in `tools/bottom_labels.json`.
- A jumper in a supply path adds a joint and some resistance: count them and give the calculated drop in the README.
- No wire-link hole under another part's body. On M5 rev A two links end under the Pololu driver, which forces it onto headers and forces the links to be fitted first (Zeke, 11 December 2026).
- Wire-link holes: a whole number of 0.1 in apart; one wire per hole, with two links of one net ending in adjacent holes joined by copper (Zeke, 11 December 2026: M5's shared 1.3 mm hole takes both wires, but separate holes are much easier); 1.3 mm only on the older boards where two wires share a hole; at least 1 mm from any surface-mount pad; at least 0.8 mm from another net's track. The last two were learned on built boards (M3's ISO_GND link, M1's SDA bridge).

### 7. Milling

- 0.4 mm clearance lets a 1/64" end mill fit every gap.
- Where a track passes another net's pad in open board, keep it 1.3 mm or more from the pad. Bantam cuts with the 1/32" end mill wherever it fits, and in a gap of about 0.8 to 1.1 mm with nothing narrower nearby it cuts alone and can leave a hairline bridge that is slow to find (M4 rev A beside R10, 4 December 2026; `docs/bench.md`). The fix is space in the layout, not Bantam's "Use detail tool everywhere", which costs milling time and 1/64" end mills (Zeke, 4 December 2026). `tools/check_gaps.py` lists the places: pad-to-track gaps of 0.79 to 1.10 mm more than 3 mm from any pad gap under 0.77 mm. A new board's build runs it with `--strict` and fails until the list is empty; the boards already built list several each and are left as they are. The 1.3 mm and the 3 mm are first figures from one bridge: check a re-routed place in Bantam's preview, and record every bridge found in the board's Errata with its gap. Tracks close to each other, and gaps beside narrower ones, need no extra space.
- Surface-mount pads are plain rectangles on a milled board, not the library's rounded rectangles: Bantam crashed on M5 rev B's rounded pads (15 December 2026, `docs/bench.md`, Mill). Change the shape in the generator when the footprint is loaded.

### 8. Look at it before showing it

The checks passed on every version Zeke sent back on 28 December 2026. Passing them is not the same as a good layout.

1. Run `tools/check_tracks.py` (KiCad's Python). It must report no ANGLE (a track off the 45° grid) and no NECK (thin, then wide again). Each CHANGE it lists needs its reason in the README.
2. Run `tools/check_gaps.py --strict` and `tools/board_fill.py`.
3. Draw the copper large with the pads and part names and look at every area of it. For each wavy track, uneven gap, lone tilted or offset part and change of width, either say why it is there or fix it. When one place is wrong, look for the same thing over the whole board.
4. In the reply, say which irregularities remain and why.

The boards built before these rules are not to be changed for them.

## Generated files

Each board's `tools/build.sh` rewrites its schematic, board, reports and drawings. Change the generator, not the output. Before running it, check whether KiCad has the project open (`pgrep -lf eeschema`, `pgrep -lf pcbnew`) and tell Zeke to reopen without saving.

A generator must not depend on the order KiCad lists pads in. The WAGO footprint has three pads to a number, and M5 rev B's first Mac build put both WAGO blocks 5 mm from where the cloud build (KiCad 7) had them (15 December 2026). Pick the pad nearest the footprint's anchor. The Pololu driver has three pads to a number, and the Outputs board's first Mac build left 7 connections open because its finished tracks start from the middle one (29 December 2026): sort the pads in the generator (`pads_of` in its `make_pcb.py`), and test by handing them back in reverse. M1's and M5 rev A's `padof` still take the first.

Nor may it depend on the last digit of a pad's position or on `GetBoundingBox()`, which differ between KiCad versions. Pads often lie exactly between two routing grid cells, and a shift of one nanometre there leaves tracks unrouted when a saved routing is laid again (tried on the Logic board, 29 December 2026: 22 of them). `drive-logic-revA/tools/make_pcb.py` rounds positions (`snap`) and works pad outlines out from size and place (`pad_box`).

A netlist written by `make_sch.py --netlist` is what the generator meant, not what is on the sheet. On the Logic board a power flag's wire touched R409's, KiCad 10 joined GND_T to +3V3_B, and the Mac's build stopped while the cloud's had passed (29 December 2026). `tools/check_sch_geometry.py <board folder>` works the connections out from the sheet and compares; run it in every build.

A `build.sh` starts with `set -e -o pipefail`. With plain `set -e`, a `make_pcb.py` that fails inside a pipe does not stop the build, and the DRC then reports 0 unconnected pads on an empty board (Outputs board, 28 December 2026).

Compile a changed `router.c` with `clang` as well as `gcc` before pushing. The Mac's `cc` is clang, which stops on errors that gcc only warns about; `-w` hides the warning. The Outputs board's first Mac build stopped there (29 December 2026).

`/board-check <folder>` runs the build checks and the doc lint.

## A board is not finished until it has these

Zeke asked where M5's `board-bottom-labeled.svg` was and why its site page had no pictures (11 December 2026): the cloud build had skipped the drawings and the page was never given figures. Before a board is called laid out, and before its mill files are handed over:

- In `docs/`, all written by `tools/build.sh`: `populate-top.svg`, `populate-bottom.svg`, `board-bottom-labeled.svg`, `board-top-labeled.svg`, `board.svg`, `circuit.svg`, `assembly-top.pdf`, `assembly-bottom.pdf`, `bom.csv`, `drc-report.txt`, `net-check.txt`, and `connector-labels.pdf` (add the board to `scripts/make_connector_labels.py`).
- Populate drawings mark polarity the way the parts are marked (Zeke, 12 December 2026, after M5's U1 went on backwards): a dot and notch at pin 1 of each IC with an enlarged view of each surface-mount IC as seen from its side, a band on each diode, + / − beside polarised leads, and a red pad that is always the side the part marks (IC pin 1, diode band, LED flat, electrolytic stripe, so − on a capacitor). Legends terse and bulleted. M5's `tools/make_assembly.py` does this; the other boards' copies do not yet.
- `tools/bottom_labels.json` with the connector and LED names, so the labeled drawings and replies use them.
- Its site page in `plan/control/` shows, as figures that link to the files, the circuit drawing (`docs/circuit.svg`, from the board's `tools/make_circuit_svg.py`), then `populate-top.svg`, `populate-bottom.svg` and `board-bottom-labeled.svg`, each with a caption, and lists the drawings in its Files table. `plan/control/m4-steering.html` is the model.
- Its site page has a **Bring-up** section (`id="bring-up"`): numbered stages from "before power" and the shorts check through power only to each function, with a table of where to measure and what to expect at each stage. The steps live on the page, where they are formatted, and the README's Bench test section links to them (Zeke, 11 December 2026). `plan/control/m5-brake.html` is the model. Connectors and pins are named as everywhere else, and results go in the README's Test log.
- If a tool will not run in the session (a cloud session has KiCad 7 only), fix the tool or say in the reply which drawing is missing. Do not skip it silently.

## Every board README has these sections

- **Status line** at the top, matching the board's row in `docs/status.md`.
- **Test log:** dated results, with readings, newest first. A result reported without a reading is recorded as "passed, as reported".
- **Errata:** what is wrong with the board as built and the fix made by hand.
- **Next rev:** changes owed to the next revision.

The site page for a board (`plan/control/`) links to the README's connector and pin tables. It does not restate them.

## When a board is milled

Tag the commit the fab files came from: `git tag m3-revB-milled <commit>`. A change after that point is a new revision, in a new folder.
