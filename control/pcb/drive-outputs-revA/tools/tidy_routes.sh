#!/bin/bash
# Lay a finished routing (tools/routes.txt) again for looks: horizontal, vertical and 45 degree runs, few bends, tracks
# that run together at one pitch, wire links square to the board. Run it after tools/search_routes.sh, then tools/build.sh.
#   tools/tidy_routes.sh [rounds] [seconds per round] [warmth]      (default 4 rounds of 50 s, on 4 cores)
# Warmth is how far it may stray from the best board on the way (4 a lot, 1 little). ROUTER_LINKS=1 spends more of the
# time on slanted wire links. Every round keeps the tidiest of four searches; no connection is ever left open.
G="$(cd "$(dirname "$0")" && pwd)"; P="$(cd "$G/.." && pwd)"
export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-/usr/share/kicad/symbols} KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-/usr/share/kicad/footprints}
KPY=${KICAD_PYTHON:-/usr/bin/python3}
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
N=${1:-4}; S=${2:-50}
export ROUTER_WORK=$W EXPLORE=$W/place.json ROUTER_VIA=${ROUTER_VIA:-9000} ROUTER_CFLAGS="-march=native -DNDIR=8" ROUTER_FENCE=1 ROUTER_NONECK=1
"$KPY" "$G/make_pcb.py" "$P" >"$W/place.log" 2>&1 || { tail -5 "$W/place.log"; exit 1; }
cd "$W" && cp "$G/routes.txt" best.st
for k in $(seq "$N"); do
  for i in 1 2 3 4; do
    ROUTER_RIPUP=0 ROUTER_ROUNDS=0 ROUTER_POLISH=0 ROUTER_NOSMOOTH=1 ROUTER_TIDY=$S ROUTER_TEMP=${3:-1.5} ROUTER_LOAD=best.st \
      ROUTER_SAVE=s$i.st ROUTER_SEED=$RANDOM ./router "$W" router.in c$i.out 2>c$i.log &
  done; wait
  if grep -h "not finished" c?.log; then echo "tools/routes.txt not changed: finish it with tools/search_routes.sh first"; exit 1; fi
  read -r cost b < <(for i in 1 2 3 4; do echo "$(sed -n 's/^tidy.*(\([0-9]*\)).*/\1/p' c$i.log) $i"; done | sort -n)
  cp "s$b.st" best.st; echo "round $k: cost $cost"
done
cp best.st "$G/routes.txt" && echo "saved to tools/routes.txt"
