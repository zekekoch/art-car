---
name: board-check
description: Check one drive-controller board before it is milled or after a change - ERC, DRC with schematic parity, the net and isolation checks, parts on hand, and the doc lint. Use when Zeke asks whether a board is ready to mill, asks for the status of a board design, or after changing a board's generator scripts. Takes the board folder name, for example "drive-sevcon-m3-revB".
---

# Check a board

Argument: the board folder under `control/pcb/`. If none is given, read `docs/status.md` and ask which board.

## 0. Preconditions

- Confirm the folder is the current revision of that module in `docs/status.md`.
- KiCad 8 or newer is needed for ERC. On a Mac: `/Applications/KiCad/KiCad.app` (10.0.8 on the Air). If `kicad-cli sch erc --help` fails, stop and say this machine cannot run the check; do not report a partial check as a pass.
- `pgrep -lf eeschema; pgrep -lf pcbnew`. If KiCad has the project open, tell Zeke to close it or to reopen without saving afterwards.

## 1. Decide: rebuild or check in place

`tools/build.sh` **overwrites the schematic and the board** from the generator scripts.

- The board has only ever been generated (the README's Regenerating section says so, and `git status` shows no hand edits to `.kicad_sch` or `.kicad_pcb`): run `KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` from the board folder.
- The board has been edited in KiCad, or has been milled (a `*-milled` tag exists for it): do not rebuild. Run the checks directly:

```bash
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
N=<folder name>
"$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch
"$CLI" pcb drc --schematic-parity --severity-all -o docs/drc-report.txt $N.kicad_pcb
[ -f tools/check_nets.py ] && python3 tools/check_nets.py .
```

## 2. Read the reports

Open `docs/erc-report.txt`, `docs/drc-report.txt` and `docs/net-check.txt` (where the board has one). Report the counts: errors, warnings, unconnected items, parity issues. Explain every warning that is not "library not in the current configuration".

## 3. Checks the tools do not make

- **Mates with its neighbours as built.** Compare each inter-board connector's pin order with the README of the board at the other end (M1 J10 to J15, M2 J40 to J42, M3 J60 and J62).
- **Sevcon side.** Every Sevcon pin named on the board agrees with the connector table in `docs/vehicle-facts.md`. Nothing ties CAN Ground (Sevcon pin 22) to B1−.
- **Isolation.** No net crosses between logic and battery zones except through the parts meant to bridge them.
- **Wire links.** No link hole within 1 mm of a surface-mount pad or 0.8 mm of another net's track.
- **Parts on hand.** Every part in `docs/bom.csv` against `control/orders/digikey-parts-owned.md`. List what is missing.
- **Rules in `control/pcb/CLAUDE.md`:** connector family, rounded corners, one tree per net, and Layout step 8 (look at the drawn copper for wavy tracks, uneven rows and offset parts).
- **Tracks.** Run `../tools/check_tracks.py $N.kicad_pcb` with KiCad's Python (path under Size and spacing). On a board laid out since 28 December 2026, an ANGLE or NECK stands in the way, and each CHANGE must have its reason in the README. Older boards are left as they are.
- **Mill gaps.** `python3 ../tools/check_gaps.py $N.kicad_pcb docs/gap-check.txt` lists pad-to-track gaps the 1/32" end mill is likely to cut alone, where it can leave a hairline bridge. On a board not yet milled these stand in the way: each track moves to 1.3 mm or more from the pad (`control/pcb/CLAUDE.md`, Layout). On a milled board, report them as places to look at under a loupe.
- **Size and spacing.** `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 ../tools/board_fill.py $N.kicad_pcb`. Report the parts' share, the share inside the parts' own extent, the empty margins and any pair of parts closer than 1.5 mm. Its warnings are not blockers: say which side could come in and which parts could move closer, or quote the README's reason. Never suggest adding a link or crowding parts to shrink a board (`control/pcb/CLAUDE.md`, Sizing).

## 4. Docs

```bash
python3 scripts/check_docs.py
```

Run from the repo root. Also confirm the README has a status line, Test log, Errata and Next rev, and that its status line matches `docs/status.md`.

## 5. Report

A short table: check, result. Then one line: ready to mill, or the list of what stands in the way. If the stage changed, update the README status line and `docs/status.md`.
