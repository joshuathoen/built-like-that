#!/bin/zsh
# Opening shot v3 (Quaternius trees + characters, low sun, sky band): two framings.
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-$(python3 tools/projcfg.py blender)}"   # path from config.local.json
OUT="$PWD/output/stills/opening_v3"; mkdir -p "$OUT"
export OAK_X=-5.8 OAK_Y=-2.8 OAK_H=6.2 OAK_S=1.3 SUN_EL=30 NB_X=2.1 NB_Y=-6.6 YOU_X=-3.6 YOU_Y=-6.2
for v in "V1:-1.2,-17.5,6.4,-1.0,-3.5,1.0,20,2.2:13" "V2:-1.4,-19,6.8,-1.2,-3.5,1.3,20,2.2:14.5"; do
  n=${v%%:*}; r=${v#*:}
  CAM=${r%%:*} FOCUS=${r##*:} SAMPLES=${SAMPLES:-96} "$BLENDER" -b -P set/scenes/lawn_opening_v3.py -- "$OUT/${n}_raw.png" 2>&1 | grep -E -i "error|traceback|Saved:"
done
