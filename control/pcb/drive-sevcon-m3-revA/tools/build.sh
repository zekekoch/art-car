#!/bin/bash
# Regenerate the M3 Sevcon throttle schematic from the scripts in this folder, then run ERC and export a PDF.
# This overwrites the schematic, so only use it if you have not edited it in KiCad.
#
# macOS, KiCad installed:   KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh
# macOS, from the disk image without installing:   KICAD_APP=/Volumes/KiCad/KiCad/KiCad.app tools/build.sh
set -e
G="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$G/.." && pwd)"
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app}
CLI=${KICAD_CLI:-$APP/Contents/MacOS/kicad-cli}
export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-$APP/Contents/SharedSupport/symbols}
N=drive-sevcon-m3-revA
cd "$P"
python3 "$G/make_lib.py" "$P"
python3 "$G/make_sch.py" "$P"
"$CLI" sch upgrade $N.kicad_sch >/dev/null
"$CLI" sch erc --severity-all -o docs/erc-report.txt $N.kicad_sch || true
"$CLI" sch export pdf -o docs/schematic.pdf $N.kicad_sch >/dev/null
"$CLI" sch export netlist --format kicadsexpr -o docs/netlist.net $N.kicad_sch >/dev/null
