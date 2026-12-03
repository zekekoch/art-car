#!/bin/bash
# Regenerate M1 Core from the scripts in this folder: library, footprints, schematic, board, rules,
# then ERC, DRC and the fab and doc exports. This overwrites the schematic and the board, so only use it
# if you have not edited them in KiCad.
#
#   KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
set -e
G="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$G/.." && pwd)"
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app}
CLI=${KICAD_CLI:-$APP/Contents/MacOS/kicad-cli}
KPY=${KICAD_PYTHON:-$APP/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-$APP/Contents/SharedSupport/symbols}
export KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-$APP/Contents/SharedSupport/footprints}
N=drive-core-m1
q() { grep -v 'create wxApp' || true; }
cd "$P"
python3 "$G/make_lib.py" "$P"
"$KPY" "$G/make_fp.py" "$P" 2>&1 | q
python3 "$G/make_sch.py" "$P"
"$CLI" sch upgrade $N.kicad_sch >/dev/null
"$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch || true
"$CLI" sch export pdf -o docs/schematic.pdf $N.kicad_sch >/dev/null
"$CLI" sch export netlist --format kicadsexpr -o docs/netlist.net $N.kicad_sch >/dev/null
[ "$1" = "--sch" ] && exit 0
"$KPY" "$G/make_pcb.py" "$P" 2>&1 | q
"$KPY" "$G/set_rules.py" $N.kicad_pcb 2>&1 | q
"$CLI" pcb drc --schematic-parity --severity-all -o docs/drc-report.txt $N.kicad_pcb || true
mkdir -p fab
"$CLI" pcb export gerbers -l B.Cu,Edge.Cuts --no-protel-ext -o fab/ $N.kicad_pcb >/dev/null
"$CLI" pcb export drill --format excellon --excellon-units mm -o fab/ $N.kicad_pcb >/dev/null
# the mill software does not list .drl files; the same Excellon data goes out as .xln and .txt
cp fab/$N.drl fab/$N.xln && mv fab/$N.drl fab/$N.txt
"$CLI" pcb export pdf -l F.Fab,F.Cu,Edge.Cuts --mode-single --black-and-white -o docs/assembly-top.pdf $N.kicad_pcb >/dev/null
"$CLI" pcb export pdf -l B.Fab,B.Cu,Edge.Cuts --mirror --mode-single -o docs/assembly-bottom.pdf $N.kicad_pcb >/dev/null
"$CLI" pcb export svg -l B.Cu,F.Cu,F.Fab,B.Fab,Edge.Cuts --mode-single --page-size-mode 2 --exclude-drawing-sheet -o docs/board.svg $N.kicad_pcb >/dev/null
# placement diagrams for populating each side
"$KPY" "$G/make_assembly.py" $N.kicad_pcb docs 2>&1 | q
# the copper side with every track, part and connector pin named, for probing a built board
"$KPY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-bottom-labeled.svg "$G/bottom_labels.json" 2>&1 | q
# the same from the part side: Teensy pins by the numbers printed on it, each with its net
"$KPY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-top-labeled.svg "$G/bottom_labels.json" --top 2>&1 | q
