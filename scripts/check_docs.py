#!/usr/bin/env python3
"""Doc lint for the art-car repo.

Fails on statements that have already been wrong once (see CLAUDE.md and
docs/vehicle-facts.md), so they cannot creep back into a README, a site page
or a generator script. Warns on Sevcon pin numbers given without a name.

    python3 scripts/check_docs.py          # exit 1 if any FAIL
    python3 scripts/check_docs.py -q       # FAIL lines only

To add a rule, append to RULES. A line is exempt when it also matches the
rule's `unless` pattern (for sentences that state the correction), or when it
carries the marker  lint:ok .
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Text files worth checking.
EXTS = {".md", ".html", ".py", ".txt", ".csv", ".ino", ".c", ".h", ".sh"}

# Records of the past and other people's files: left as they are.
SKIP_DIRS = (
    ".git", "history", "node_modules", "__pycache__",
    os.path.join("base vehicle", "byron-handover"),
    os.path.join("base vehicle", "Programming Resources Background"),
    os.path.join("base vehicle", "walkthrough"),
    "notebook", "model", "sketches", "img",
)
# Files that explain the old mistakes on purpose.
SKIP_FILES = {
    "docs/vehicle-facts.md", "CLAUDE.md", "scripts/check_docs.py",
    "history.html", "project.html",
    ".claude/skills/record-fact/SKILL.md",
}

CORRECTION = r"\bnot\b|\bnever\b|used to|wrong|corrected|termination|\bterm\b|mix-up|lint:ok"

# (level, name, pattern, unless, message)
RULES = [
    ("FAIL", "can-low-pin-23",
     r"CAN[ _-]?L(ow)?\b[^.|\n]{0,40}\bpin\s*23\b|\bpin\s*23\b[^.|\n]{0,25}CAN[ _-]?L(ow)?\b",
     CORRECTION,
     "CAN Low is Sevcon pin 15; pin 23 is the termination link."),
    ("FAIL", "ac-motor",
     r"\bAC (traction )?motor\b|\bAC induction\b|motor (is|must be) AC\b",
     CORRECTION + r"|\bDC\b",
     "The controller is a Gen4 DC driving a sep-ex brushed DC motor."),
    ("FAIL", "can-ground-to-b-minus",
     r"CAN[ _-]?(G(rou)?nd|GND)[^.\n]{0,60}(to|on|with) B1?[−-](?![0-9A-Za-z])",
     r"\bnot\b|\bnever\b|[Nn]othing|\b[Nn]o\b|isolated|\boff\b|should not|lint:ok",
     "CAN Ground (Sevcon pin 22) never connects to B−: the port is isolated."),
    ("FAIL", "old-pcb-path",
     r"base vehicle/pcb/",
     r"lint:ok",
     "Boards live in control/pcb/, not 'base vehicle/pcb/'."),
    ("FAIL", "ac-gen4-manual",
     r"Gen4 Product Manual V3",
     CORRECTION + r"|\bAC\b",
     "That is the AC Gen4 manual. Use manuals/Gen4 DC Product Guide.pdf."),
    ("WARN", "bare-sevcon-pin",
     r"Sevcon(?:'s)? pins?\s*\d+\b",
     r"(?i)CAN|FS1|REV|FWD|throttle|wiper|key|contactor|termin|supply|ground|"
     r"digital input|pot\b|forward|reverse|foot|lint:ok",
     "Give the pin's name with its number: 'CAN Ground (Sevcon pin 22)'."),
]


def files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        rel = "" if rel == "." else rel
        dirnames[:] = [
            d for d in dirnames
            if not any(os.path.join(rel, d) == s or d == s for s in SKIP_DIRS)
            and not (d == "worktrees" and rel == ".claude")
        ]
        for f in filenames:
            p = os.path.join(rel, f)
            if os.path.splitext(f)[1].lower() in EXTS and p not in SKIP_FILES:
                yield p


def strip_tags(line):
    return re.sub(r"<[^>]+>", " ", line)


def main():
    quiet = "-q" in sys.argv[1:]
    compiled = [(lv, n, re.compile(p), re.compile(u), m) for lv, n, p, u, m in RULES]
    fails = warns = 0
    for path in sorted(files()):
        try:
            with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for i, raw in enumerate(lines, 1):
            if len(raw) > 4000:          # minified or generated data
                continue
            line = strip_tags(raw) if path.endswith(".html") else raw
            for level, name, pat, unless, msg in compiled:
                if pat.search(line) and not unless.search(line):
                    if level == "FAIL":
                        fails += 1
                    else:
                        warns += 1
                        if quiet:
                            continue
                    print(f"{level} {path}:{i} [{name}] {msg}")
                    print(f"     {line.strip()[:160]}")
    print(f"check_docs: {fails} fail, {warns} warn")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
