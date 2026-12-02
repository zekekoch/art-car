#!/bin/bash
# Regenerate the one-board M3 schematic from the scripts in this folder, then run ERC and export
# the PDF, SVG and netlist into docs/. This overwrites the schematic, so only use it until the
# schematic has been edited in KiCad.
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
python3 "$G/make_lib.py" "$P"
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
