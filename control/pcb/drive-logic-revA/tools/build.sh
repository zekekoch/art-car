#!/bin/bash
# Regenerate the Logic board from the scripts in this folder: footprints, schematic, netlist and its checks, then
# the board (placed and routed), rules, DRC, and the fab and assembly outputs.
# This overwrites the schematic and the board, so only use it until they have been edited in KiCad.
# --sch stops after the schematic.
#
# macOS, KiCad installed:  tools/build.sh   (or KICAD_APP=/path/to/KiCad.app tools/build.sh)
# Linux (kicad-cli on PATH, symbols in /usr/share/kicad/symbols):  tools/build.sh
#
# KiCad 8 and up: ERC, the schematic PDF, KiCad's own netlist, DRC with schematic parity, and the mill-gap check.
# KiCad 7 (cloud sessions): none of those exist or it cannot read the schematic. The netlist then comes from
# make_sch.py itself and DRC from pcbnew's WriteDRCReport; docs/erc-report.txt is not rewritten and
# docs/gap-check.txt comes from the stand-in check_gaps7.py. Rev A was first built this way (28 December 2026); run this on a Mac before milling.
set -e -o pipefail
G="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$G/.." && pwd)"
N=drive-logic-revA
if [ -n "$KICAD_APP" ] || [ -d /Applications/KiCad/KiCad.app ]; then
  APP=${KICAD_APP:-/Applications/KiCad/KiCad.app}
  CLI=${KICAD_CLI:-$APP/Contents/MacOS/kicad-cli}
  export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-$APP/Contents/SharedSupport/symbols}
  KPY=${KICAD_PYTHON:-$APP/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
  export KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-$APP/Contents/SharedSupport/footprints}
else
  CLI=${KICAD_CLI:-kicad-cli}
  export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-/usr/share/kicad/symbols}
  KPY=${KICAD_PYTHON:-/usr/bin/python3}
  export KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-/usr/share/kicad/footprints}
fi
cd "$P"
q() { grep -v 'create wxApp' || true; }
NEW=0; MS=""; "$CLI" sch erc --help >/dev/null 2>&1 && NEW=1 && MS="--mode-single"     # KiCad 8 and up
python3 "$G/make_fp.py" "$P"
python3 "$G/make_lib.py" "$P"
if [ $NEW = 1 ]; then
  python3 "$G/make_sch.py" "$P"
  "$CLI" sch upgrade $N.kicad_sch >/dev/null
  "$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch || true
  echo "ERC entries:"; grep -A2 -E '^\[[a-z_]+\]' docs/erc-report.txt || true
  "$CLI" sch export pdf -o docs/schematic.pdf $N.kicad_sch >/dev/null
  "$CLI" sch export netlist --format kicadsexpr -o docs/netlist.net $N.kicad_sch >/dev/null
else
  echo "kicad-cli $("$CLI" version) cannot read this schematic: no ERC, no schematic PDF; the netlist comes from make_sch.py" >&2
  python3 "$G/make_sch.py" "$P" --netlist
fi
# wires that touch by accident on the sheet: only KiCad 8 and up joins them, so look for them here too
python3 "$G/../../tools/check_sch_geometry.py" "$P"
python3 "$G/make_bom.py" docs/netlist.net docs/bom.csv
python3 "$G/check_nets.py" "$P" >/dev/null || echo "check_nets.py found problems: see docs/net-check.txt" >&2
[ "$1" = "--sch" ] && exit 0
# board: place, then route from tools/routes.txt (found by tools/search_routes.sh), rules, DRC, then fab and assembly outputs
"$KPY" "$G/make_pcb.py" "$P" 2>&1 | q
"$KPY" "$G/set_rules.py" $N.kicad_pcb 2>&1 | q
if [ $NEW = 1 ]; then
  "$CLI" pcb drc --schematic-parity --severity-all -o docs/drc-report.txt $N.kicad_pcb || true
  # pad-to-track gaps the 1/32" end mill cuts alone: a new board fails until the list is empty (control/pcb/CLAUDE.md, Layout)
  python3 "$G/../../tools/check_gaps.py" --strict $N.kicad_pcb docs/gap-check.txt >/dev/null || { echo "mill-gap check failed:" >&2; cat docs/gap-check.txt >&2; exit 1; }
else
  "$KPY" "$G/drc7.py" $N.kicad_pcb docs/drc-report.txt 2>&1 | q
  "$KPY" "$G/../../tools/check_gaps7.py" $N.kicad_pcb docs/gap-check.txt 2>&1 | q
fi
echo "DRC entries by kind:"; grep -oE '^\[[a-z_]+\]' docs/drc-report.txt | sort | uniq -c || true
# tracks off the 45 degree grid, supplies that go thin and wide again, and every width change (Layout, Track widths)
"$KPY" "$G/../../tools/check_tracks.py" $N.kicad_pcb docs/track-check.txt 2>&1 | q
mkdir -p fab
"$CLI" pcb export gerbers -l B.Cu,Edge.Cuts --no-protel-ext -o fab/ $N.kicad_pcb >/dev/null
"$CLI" pcb export drill --format excellon --excellon-units mm -o fab/ $N.kicad_pcb >/dev/null
# the mill software does not list .drl files; the same Excellon data goes out as .xln and .txt
cp fab/$N.drl fab/$N.xln && mv fab/$N.drl fab/$N.txt
"$CLI" pcb export pdf -l F.Fab,F.Cu,Edge.Cuts $MS --black-and-white -o docs/assembly-top.pdf $N.kicad_pcb >/dev/null
"$CLI" pcb export pdf -l B.Fab,B.Cu,Edge.Cuts --mirror $MS -o docs/assembly-bottom.pdf $N.kicad_pcb >/dev/null
"$CLI" pcb export svg -l B.Cu,F.Cu,F.Fab,B.Fab,Edge.Cuts $MS --page-size-mode 2 --exclude-drawing-sheet -o docs/board.svg $N.kicad_pcb >/dev/null
"$KPY" "$G/make_assembly.py" $N.kicad_pcb docs 2>&1 | q
python3 "$G/make_circuit_svg.py" | q
"$KPY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-bottom-labeled.svg "$G/bottom_labels.json" 2>&1 | q
"$KPY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-top-labeled.svg "$G/bottom_labels.json" --top 2>&1 | q
# copper and parts against the outline (control/pcb/CLAUDE.md, Sizing)
"$KPY" "$G/../../tools/board_fill.py" $N.kicad_pcb 2>&1 | grep -v -E 'create wxApp|Debug: Adding duplicate' > docs/board-fill.txt || true
rm -f $N.kicad_prl
