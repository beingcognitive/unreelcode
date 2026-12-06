#!/bin/zsh
# The final render: 1080 x 1920, 32 samples (adaptive, denoised), all 1798 frames into out/full in 48-frame Blender
# sessions (about 40 s a frame on an Apple M-series GPU: about 20 hours). Frames that exist are skipped, so it can be
# stopped and run again. LOCK=<file> takes that lock for every Blender session, to share a GPU.
cd "$(dirname "$0")/.."
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; [ -n "$LOCK" ] && B="lockf $LOCK $B"
PY=${PY:-../.venv/bin/python}; O=out/full; mkdir -p $O
NF=$($PY -c "import json; print(json.load(open('out/timeline.json'))['n3d'])")
for pass in 1 2; do                     # pass 2 fills any frames a crashed session left out
  for a in $(seq 0 48 $((NF-1))); do
    b=$((a+48)); [ $b -gt $NF ] && b=$NF; need=0
    for f in $(seq $a $((b-1))); do [ ! -f $O/$(printf %05d $f).png ] && need=1 && break; done
    [ $need -eq 0 ] && continue
    ${=B} -b --factory-startup --python scene.py -- frames --a $a --b $b --res 1.0 --samples 32 --dir $O >> out/render_full.log 2>&1
    echo "chunk $a-$b: $(ls $O/*.png | wc -l | tr -d ' ')/$NF frames"
  done
done
