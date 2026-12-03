# Drive controller boards: rules for this folder

Read `docs/status.md` for which folder is the current revision of each module before reviewing or changing a board. A folder name alone has misled a session before (2 December 2026: the rev A M3 folder, then named `drive-sevcon-m3`, was reviewed when the one-board rev B was current). Folders now carry their revision; a new revision gets a new folder.

## Parts and connectors

- Check `control/orders/digikey-parts-owned.md` before choosing a part. Say which parts are not in it.
- Molex SL (2.54 mm) for signal connectors. WAGO 2601 lever blocks only where wire gauge or current needs them.
- 1206 for surface-mount passives. DIP or through-hole where Zeke has the part or routing needs the room.
- Write values as his bins have them: 0.1 µF, not 100 nF.
- Describe a board from its current README and files. M1 is mostly surface-mount with some through-hole; do not call the boards all through-hole.

## Layout

Boards are milled on an Othermill from single-sided FR-1 (`docs/bench.md`).

- 0.4 mm clearance and 0.4 mm minimum track, so a 1/64" end mill fits every gap.
- Size the outline to the parts before routing. Connectors sit next to the parts they serve.
- Rounded corners on tracks, no 90° angles.
- Each net is one tree: a branch joins the copper its net already has. No two tracks of one net side by side.
- The isolation gap between logic and battery zones is a 4 mm margin. It may bend around parts as long as the width holds.
- Wire-link holes: a whole number of 0.1 in apart; 1.3 mm where two wires share a hole; at least 1 mm from any surface-mount pad; at least 0.8 mm from another net's track. The last two were learned on built boards (M3's ISO_GND link, M1's SDA bridge).

## Generated files

Each board's `tools/build.sh` rewrites its schematic, board, reports and drawings. Change the generator, not the output. Before running it, check whether KiCad has the project open (`pgrep -lf eeschema`, `pgrep -lf pcbnew`) and tell Zeke to reopen without saving.

`/board-check <folder>` runs the build checks and the doc lint.

## Every board README has these sections

- **Status line** at the top, matching the board's row in `docs/status.md`.
- **Test log:** dated results, with readings, newest first. A result reported without a reading is recorded as "passed, as reported".
- **Errata:** what is wrong with the board as built and the fix made by hand.
- **Next rev:** changes owed to the next revision.

The site page for a board (`plan/control/`) links to the README's connector and pin tables. It does not restate them.

## When a board is milled

Tag the commit the fab files came from: `git tag m3-revB-milled <commit>`. A change after that point is a new revision, in a new folder.
