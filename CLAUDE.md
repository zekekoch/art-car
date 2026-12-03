# Art car: notes for anyone (person or agent) working in this repo

## Start of a session

1. Pull. The session-start hook reports when this checkout is behind `origin/master` or has uncommitted work; act on what it says before reading anything else.
2. Read `docs/status.md`: which revision of each board is current, what stage it is at, and the next step.
3. Read the files below that the task touches.

| File | Holds |
|---|---|
| `docs/status.md` | State of every board, firmware and the next step |
| `docs/vehicle-facts.md` | What has been measured or confirmed on the car, with sources |
| `docs/bench.md` | Tools, parts on hand, computers, drawing and ordering preferences |
| `control/pcb/CLAUDE.md` | Board design rules; loads when working in that folder |
| `project.html` | Decisions (with why) and lessons learned |
| `README.md` | Map of the repo and the site |

## Nothing lives only in a chat or in Claude's memory

Claude's private memory is switched off for this project (`.claude/settings.json`): it does not cross computers, people or cloud sessions. Whatever is worth keeping goes into the repo, in the same session it came up:

- A measurement or confirmed fact about the car → `docs/vehicle-facts.md`, with the date, the readings and how they were taken. Then correct every README and site page (`plan/`) that says otherwise. `/record-fact` does this.
- A bench result → the board README's Test log.
- A decision → a row in the Decisions table on `project.html`, with the why, in the same commit as the change.
- A preference of Zeke's, a tool, a part on hand → `docs/bench.md` or `control/pcb/CLAUDE.md`.
- A change of state → `docs/status.md`.

End a session with `/wrap`: it commits, pushes, updates `docs/status.md` and lists anything said in the session that is not yet written down.

One session per board or topic. A long session that covers several boards loses its early detail when its context is summarised.

## Read before touching anything on the Sevcon

`docs/vehicle-facts.md` is the record of what has been measured or confirmed on the car, with sources. Read it before designing, wiring or documenting anything that connects to the Sevcon Gen4 DC. Where it disagrees with a manual, a README or a drawing, it wins; fix the other document.

Facts that have already been got wrong once:

- **The Sevcon's CAN port is isolated from B−** (measured 3 December 2026). Its reference is CAN Ground (Sevcon pin 22). Connect CAN High (Sevcon pin 8), CAN Low (Sevcon pin 15) and CAN Ground (Sevcon pin 22) to a transceiver at logic potential. Never tie CAN Ground to B1−, and do not put an isolated transceiver with its bus side on B1− in the path (M3's U3, ISO1050, must stay unfitted).
- **CAN Low is Sevcon pin 15; pin 23 is the termination link**, not CAN Low.
- **The controller is a Gen4 DC**, not an AC Gen4. Use `manuals/Gen4 DC Product Guide.pdf`.
- **The throttle, FWD, REV and FS1 inputs are referenced to B−**, unlike CAN. They stay isolated from logic ground.

## One fact, one home

The Sevcon connector table is in `docs/vehicle-facts.md`. A board's connector and pin tables are in its README. Other pages link to those tables; they do not copy them. `scripts/check_docs.py` fails on statements already known to be wrong; run it before committing a doc change.

## Writing

- Name a pin and give its number together: "CAN Ground (Sevcon pin 22)", never a bare "pin 22". This holds for every connector and every mention, in replies as well as in docs.
- Capacitor values as Zeke's bins label them: 0.1 µF, not 100 nF.
- SVGs must open correctly in Adobe Illustrator: no `paint-order`; see `docs/bench.md`.
