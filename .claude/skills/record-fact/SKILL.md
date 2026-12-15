---
name: record-fact
description: Record something measured or confirmed on the car in docs/vehicle-facts.md, then find and correct every README, drawing and site page that says otherwise. Use when Zeke reports a reading, reads a label or nameplate, or a manual turns out to disagree with the car.
---

# Record a vehicle fact

A fact that lives only in the chat is not recorded. A fact recorded in one file while three others still say the opposite is worse.

## 1. Pin down the fact

Before writing, have all of these. Ask Zeke for whichever is missing:

- **What** was measured or read, in one sentence.
- **The readings**, as numbers with units, exactly as he gave them.
- **How**: instrument, where the probes were, what was powered, what was unplugged.
- **When**: today's date unless he says otherwise.
- **What it does not show** (for example: a DC multimeter reading says nothing about a voltage rating).

Name every pin with its number: "CAN Ground (Sevcon pin 22)".

## 2. Write it into `docs/vehicle-facts.md`

- Put it in the section it belongs to, or add a row to the right table. Fill the Source column.
- For a measurement, add a small table: measurement, reading, and what it would have read if the opposite were true.
- If it overturns something the page said, move the old statement to "Earlier mix-ups, settled" with one line on where the mistake came from.
- Update the "Last checked" date.

## 3. Sweep for contradictions

Search the whole repo for the old statement, by pin number, part name and plain words:

```bash
grep -rnI --exclude-dir=.git --exclude-dir=history -e '<old wording>' -e '<pin or part>' .
```

Check at least: the root `CLAUDE.md`, `control/pcb/drive-board-wiring.md`, every board README under `control/pcb/`, `plan/control.html` and the pages in `plan/control/`, `plan/power.html`, `plan/base-vehicle.html`, and the generators that draw pinouts and circuits (`tools/make_circuit_svg.py`, pinout PNGs under `base vehicle/`). Leave `history/` and Byron's handover files as they are: they are records.

Fix each one, or replace the restated fact with a link to `docs/vehicle-facts.md`. If a drawing is generated, change the generator and rebuild; do not edit the output.

## 4. Stop it coming back

- If the fact has already been got wrong once, add it to "Facts that have already been got wrong once" in the root `CLAUDE.md`.
- If the wrong version has a recognisable wording, add a rule for it to `RULES` in `scripts/check_docs.py`, then run `python3 scripts/check_docs.py`.

## 5. Say what it changes

Tell Zeke which boards, wiring or plans the fact affects, and add the consequence to the board README (Errata or Next rev) and `docs/status.md` if a stage or next step moves.
