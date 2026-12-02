#!/bin/zsh
# Render the three approved-candidate framings of the opening shot (look v2).
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-$(python3 tools/projcfg.py blender)}"   # path from config.local.json
OUT="$PWD/output/stills/opening_v2"; mkdir -p "$OUT"
for v in "Z1:-3,-24,10,-1.2,-6.5,2.0,26,2.2:17" "Z2:-3,-23,13,-1.6,-6.5,1.2,26,2.2:17.5" "Z3:-1,-22,15,-1.6,-7,0.6,24,2.2:18"; do
  n=${v%%:*}; r=${v#*:}
  CAM=${r%%:*} FOCUS=${r##*:} SAMPLES=${SAMPLES:-96} "$BLENDER" -b -P set/scenes/lawn_opening_v2.py -- "$OUT/${n}_raw.png" 2>&1 | grep -E -i "error|traceback|Saved:"
done
