#!/bin/bash
# Regenerate the one-board M3 from the scripts in this folder: library, footprints, schematic, ERC and
# its exports, then the board (placed and routed), DRC and the fab and assembly outputs. This overwrites
# the schematic and the board, so only use it until they have been edited in KiCad. --sch stops after
# the schematic.
#
# Connector style is open (see README): M3_CONN=wago (default placeholder) or M3_CONN=microfit.
#
# macOS, KiCad installed:  KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
# Linux (kicad-cli on PATH, symbols in /usr/share/kicad/symbols):  tools/build.sh
set -e
G="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$G/.." && pwd)"
N=drive-sevcon-m3-oneboard
if [ -n "$KICAD_APP" ] || [ -d /Applications/KiCad/KiCad.app ]; then
  APP=${KICAD_APP:-/Applications/KiCad/KiCad.app}
  CLI=${KICAD_CLI:-$APP/Contents/MacOS/kicad-cli}
  export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-$APP/Contents/SharedSupport/symbols}
else
  CLI=${KICAD_CLI:-kicad-cli}
  export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-/usr/share/kicad/symbols}
fi
cd "$P"
KPY=${KICAD_PYTHON:-$APP/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-$APP/Contents/SharedSupport/footprints}
q() { grep -v 'create wxApp' || true; }
python3 "$G/make_lib.py" "$P"
"$KPY" "$G/make_fp.py" "$P" 2>&1 | q
python3 "$G/make_sch.py" "$P"
if "$CLI" sch erc --help >/dev/null 2>&1; then      # KiCad 8 and up
  "$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch || true
else
  echo "kicad-cli $("$CLI" version) has no ERC; run this script with KiCad 8 or newer for docs/erc-report.txt" >&2
fi
"$CLI" sch export pdf -o docs/schematic.pdf $N.kicad_sch >/dev/null
"$CLI" sch export svg -o docs $N.kicad_sch >/dev/null && mv -f docs/$N.svg docs/schematic.svg
"$CLI" sch export netlist --format kicadsexpr -o docs/netlist.net $N.kicad_sch >/dev/null
python3 "$G/make_bom.py" docs/netlist.net docs/bom.csv
python3 "$G/check_nets.py" "$P" >/dev/null || echo "check_nets.py found problems: see docs/net-check.txt" >&2
python3 "$G/make_circuit_svg.py" "$P"
[ "$1" = "--sch" ] && exit 0
# board: place and route, rules, DRC with schematic parity, then fab and assembly outputs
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
"$KPY" "$G/make_assembly.py" $N.kicad_pcb docs 2>&1 | q
"$KPY" "$G/../../tools/make_bottom_labeled.py" $N.kicad_pcb docs/board-bottom-labeled.svg "$G/bottom_labels.json" 2>&1 | q
rm -f $N.kicad_prl
