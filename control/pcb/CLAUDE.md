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

Boards are milled on an Othermill from single-sided FR-1 (`docs/bench.md`).

- 0.4 mm clearance and 0.4 mm minimum track, so a 1/64" end mill fits every gap.
- Size the outline to the parts before routing (see Sizing, below). Connectors sit next to the parts they serve.
- Where a track passes another net's pad in open board, keep it 1.3 mm or more from the pad. Bantam cuts with the 1/32" end mill wherever it fits, and in a gap of about 0.8 to 1.1 mm with nothing narrower nearby it cuts alone and can leave a hairline bridge that is slow to find (M4 rev A beside R10, 4 December 2026; `docs/bench.md`). The fix is space in the layout, not Bantam's "Use detail tool everywhere", which costs milling time and 1/64" end mills (Zeke, 4 December 2026). `tools/check_gaps.py` lists the places: pad-to-track gaps of 0.79 to 1.10 mm more than 3 mm from any gap the 1/32" cannot enter. A new board's build runs it with `--strict` and fails until the list is empty; the boards already built list 4 to 6 each and are left as they are. The 1.3 mm and the 3 mm are first figures from one bridge: check a re-routed place in Bantam's preview, and record every bridge found in the board's Errata with its gap. Tracks close to each other, and gaps beside narrower ones, need no extra space.
- No wire-link hole under another part's body. On M5 rev A two links end under the Pololu driver, which forces it onto headers and forces the links to be fitted first (Zeke, 11 December 2026).
- No stair-step jogs in a track: one bend, one smooth corner. M5 rev B's `make_pcb.py` straightens runs of short jogs before it rounds corners; copy that pass into a new board's generator. Runs of short jogs and bumps at corner ends leave the gap beside them milled rough (M5 rev A, Zeke, 11 December 2026).
- Tracks run horizontally, vertically or at 45°, with few bends, and tracks that run together keep one spacing. The Logic board's first routing, pulled tight at any angle, looked "jagged" and "kind of random" (Zeke, 28 December 2026). A router that counts only length and wire links does this; `drive-logic-revA/tools/tidy_routes.sh` lays a finished routing again with a price on bends, jogs and slanted links.
- A small part sits in line with the pad it connects to, so its track is one straight run. Zeke asked for this on the Logic board, where resistors and capacitors a millimetre or two to the side of their Teensy pins gave a row of wavy tracks (28 December 2026). Where the pins are 2.54 mm apart, two rows staggered by 5.4 mm keep 1206 pads 1.5 mm from each other. Without room for two rows, one evenly spaced row (3.3 mm for 1206) with a short bend is better than pads closer than 1.5 mm (Zeke, 28 December 2026).
- A supply or ground track keeps one width from pad to pad. A wide track that goes thin for a stretch and then wide again is a mistake (Zeke, 28 December 2026, the Logic board's 5 V beside JP1), and every change of width is to be intentional: only from a main track to a thinner branch, at a pad or where the branch leaves, and the branch stays thin to its end. List the changes, with reasons, in the board's README. Make room by moving the pad or the neighbouring track; `drive-logic-revA/tools/make_pcb.py` prints `NECK` where a 5 V track still does it.
- Rounded corners on tracks, no 90° angles. M5 draws them as chains of short straight tracks, not arcs, because Bantam crashed on its arcs (`docs/bench.md`, Mill); do the same on a new board.
- Surface-mount pads are plain rectangles on a milled board, not the library's rounded rectangles: Bantam crashed on M5 rev B's rounded pads (15 December 2026, `docs/bench.md`, Mill). Change the shape in the generator when the footprint is loaded.
- **Test points.** A board gets a test pin for each thing Zeke has to clip onto with the cables plugged in: logic ground, each supply rail, and any input he jumpers or output he meters during bring-up (on a motor board: the supply and both outputs). Each is one 0.1 in header pin on the top side (2.0 mm pad, 1.0 mm hole), not a row, with a 2.6 mm square kept clear of other top-side parts for a 1 x 1 jumper-wire housing as a cap. A point probed once and never again needs none, nor does a module's own tall pin. List them in the README (Test pins) and use them in the Bring-up steps (Zeke, 15 December 2026, M5 rev B).
- Before adding a wire link, try a 0 Ω 2512 on the copper side: two or three 0.4 mm tracks pass between its pads, and it goes on with the other surface-mount parts (M5 rev B, 15 December 2026). A 2512 spans up to five tracks at 0.8 mm pitch, a 2010 three and a 1210 one. Zeke asked for the Logic board's wire links to be replaced this way (28 December 2026). When a net must cross more than that, change the order first: Teensy pins, buffer gates, or a resistor that can straddle the track. Name it JPn and list it in `not_connectors` in `tools/bottom_labels.json`.
- A generator must not depend on the order KiCad lists pads in. The WAGO footprint has three pads to a number, and M5 rev B's first Mac build put both WAGO blocks 5 mm from where the cloud build (KiCad 7) had them (15 December 2026). Pick the pad nearest the footprint's anchor. M1's and M5 rev A's `padof` still take the first.
- Each net is one tree: a branch joins the copper its net already has. No two tracks of one net side by side.
- The isolation gap between logic and battery zones is a 4 mm margin. It may bend around parts as long as the width holds.
- Wire-link holes: a whole number of 0.1 in apart; one wire per hole, with two links of one net ending in adjacent holes joined by copper (Zeke, 11 December 2026: M5's shared 1.3 mm hole takes both wires, but separate holes are much easier); 1.3 mm only on the older boards where two wires share a hole; at least 1 mm from any surface-mount pad; at least 0.8 mm from another net's track. The last two were learned on built boards (M3's ISO_GND link, M1's SDA bridge).

## Sizing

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

## Generated files

Each board's `tools/build.sh` rewrites its schematic, board, reports and drawings. Change the generator, not the output. Before running it, check whether KiCad has the project open (`pgrep -lf eeschema`, `pgrep -lf pcbnew`) and tell Zeke to reopen without saving.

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
