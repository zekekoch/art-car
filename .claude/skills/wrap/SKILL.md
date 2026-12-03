---
name: wrap
description: End an art-car session. Records what the session learned in the repo, updates docs/status.md, runs the doc lint, commits and pushes. Use when Zeke says "wrap", "wrap up", "we're done for today" or asks to close out a session.
---

# Wrap up a session

The goal: another session, on the other Mac or in the cloud, can pick up from the repo alone.

## 1. Find what is not written down yet

Go back through this conversation and list every item of these kinds, then check whether the repo already holds it:

| Kind | Home |
|---|---|
| A reading or fact about the car | `docs/vehicle-facts.md` (use `/record-fact`) |
| A bench result, pass or fail, with readings | the board README's **Test log** |
| A fault found on a built board and its hand fix | the board README's **Errata** |
| A change owed to the next revision | the board README's **Next rev** |
| A decision, with its reason | Decisions table on `project.html`, newest first |
| A preference, tool or part Zeke mentioned | `docs/bench.md` or `control/pcb/CLAUDE.md` |

Write the missing ones. Quote readings as Zeke gave them; if he reported a pass without a reading, write "passed, as reported". Do not write anything to Claude's private memory.

## 2. Update `docs/status.md`

- Move any board whose stage changed, with the date.
- Rewrite **Next step** to what Zeke would do first next time.
- Change the "Last updated" date.

## 3. Check

```bash
python3 scripts/check_docs.py
```

Fix every FAIL. Read the WARN lines and fix the ones that are real.

## 4. Commit and push

- `git status` first. If there are changes this session did not make (another session shares this folder), leave them out of the commit and tell Zeke which files they are.
- One commit per topic, with a message that says what changed on the car or the board, not "wrap up".
- `git pull --rebase`, then `git push`. If the push is refused, say so; do not force.
- If a board was milled this session, tag the commit its fab files came from: `git tag <board>-rev<letter>-milled <commit>` and `git push origin <tag>`.

## 5. Report

Three lines at most: what was recorded and where, what was pushed, and the next step from `docs/status.md`. Name anything that could not be recorded and why.
