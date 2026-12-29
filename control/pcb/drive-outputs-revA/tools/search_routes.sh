#!/bin/bash
# Search for a better routing and keep it in tools/routes.txt. Only needed after a part, a net or a placement changes.
#   tools/search_routes.sh [rounds] [seconds per round]      (default 8 rounds of 60 s, on 4 cores)
# Each round starts four searches from the best routing so far with different random seeds (router.c, lns) and keeps
# the best: fewest open connections first, then the lowest cost (track length plus a charge for every wire link hole).
# ROUTER_JUMP=1 with ROUTER_TIDY lets router.c try 0 ohm resistors instead of wire links and leave a net open at a cost;
# each one it finds must then become a JP in tools/jumpers.py. ROUTER_CHECK=1 lists what is wrong with a routing.
# It starts from tools/routes.txt, or from nothing if that file is missing. Then run tools/tidy_routes.sh and tools/build.sh.
G="$(cd "$(dirname "$0")" && pwd)"; P="$(cd "$G/.." && pwd)"
export KICAD_SYMBOL_DIR=${KICAD_SYMBOL_DIR:-/usr/share/kicad/symbols} KICAD_FOOTPRINT_DIR=${KICAD_FOOTPRINT_DIR:-/usr/share/kicad/footprints}
KPY=${KICAD_PYTHON:-/usr/bin/python3}
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
N=${1:-8}; S=${2:-60}
export ROUTER_WORK=$W EXPLORE=$W/place.json ROUTER_VIA=${ROUTER_VIA:-4000} ROUTER_CFLAGS="-march=native -DNDIR=8" ROUTER_FENCE=1 ROUTER_NONECK=1
"$KPY" "$G/make_pcb.py" "$P" >"$W/place.log" 2>&1 || { tail -5 "$W/place.log"; exit 1; }
cd "$W"
if [ -s "$G/routes.txt" ]; then cp "$G/routes.txt" best.st
else ROUTER_ROUNDS=2 ROUTER_RIPUP=$S ROUTER_PEN=10 ROUTER_RHINC=0.5 ROUTER_SAVE=best.st ./router "$W" router.in first.out 2>first.log; fi
for k in $(seq "$N"); do
  for i in 1 2 3 4; do
    ROUTER_RIPUP=0 ROUTER_ROUNDS=0 ROUTER_POLISH=0 ROUTER_LNS=$S ROUTER_LOAD=best.st ROUTER_SAVE=s$i.st ROUTER_SEED=$RANDOM \
      ./router "$W" router.in c$i.out 2>c$i.log &
  done; wait
  for i in 1 2 3 4; do echo "$(grep polish c$i.log | sed 's/.*to \([0-9]*\), open \([0-9]*\)/\2 \1/') $i"; done | sort -n -k1 -k2 >rank
  read -r open cost b <rank; cp "s$b.st" best.st
  echo "round $k: $open open, cost $cost"
done
[ "$open" = 0 ] && cp best.st "$G/routes.txt" && echo "saved to tools/routes.txt" || echo "still $open open: tools/routes.txt not changed"
