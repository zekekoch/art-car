#!/bin/bash
# Regenerate the whole project from the scripts in this folder, then run ERC and DRC.
# This overwrites the schematic and board, so only use it if you have not edited them in KiCad.
#
# Linux: works as is.  macOS: point the variables at KiCad.app, e.g.
#   KICAD_PYTHON=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
#   KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
#   KICAD_SYMBOL_DIR=/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols
#   KICAD_FOOTPRINT_DIR=/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints
set -e
G="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$G/.." && pwd)"
PY=${KICAD_PYTHON:-/usr/bin/python3}
CLI=${KICAD_CLI:-kicad-cli}
N=sevcon-photomos-interface
cd "$P"
"$PY" "$G/make_lib.py" "$P"
"$PY" "$G/make_sch.py" "$P"
"$CLI" sch upgrade $N.kicad_sch >/dev/null
"$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch
"$CLI" sch export netlist --format kicadsexpr -o netlist.net $N.kicad_sch >/dev/null
"$PY" "$G/make_pcb.py" "$P"
"$PY" "$G/set_rules.py" $N.kicad_pcb
rm -f netlist.net
"$CLI" pcb drc --schematic-parity --severity-all -o docs/drc-report.txt $N.kicad_pcb
# the copper side with every track, part and connector pin named, for probing a built board
"$PY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-bottom-labeled.svg "$G/bottom_labels.json"
