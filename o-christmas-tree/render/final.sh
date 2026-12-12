#!/bin/zsh
# The final render: 1080 x 1920 (res 1.0), 32 samples (adaptive 0.02, denoised), story frames -23..1430 into out/frames
# as film frames f_0000..f_1453 (film index = story frame + 23: the opening hop's 0.78 s pre-roll, rig.PRE), in
# 48-frame Blender sessions (about 10 s a frame on an Apple M-series GPU: about 4 hours). A chunk whose frames all exist
# is skipped, so it can be stopped and run again. LOCK=<file> takes that lock for every Blender session, to share a GPU.
cd "$(dirname "$0")/.."
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; [ -n "$LOCK" ] && B="lockf $LOCK $B"
PY=${PY:-../.venv/bin/python}; OUT=out/frames; mkdir -p $OUT out/chunks
for f0 in $(seq -23 48 1430); do
  f1=$((f0 + 47)); [ $f1 -gt 1430 ] && f1=1430
  need=0; for k in $(seq $((f0 + 23)) $((f1 + 23))); do [ -f $OUT/$(printf "f_%04d.png" $k) ] || need=1; done
  [ $need -eq 0 ] && continue
  C=out/chunks/c_$f0; /bin/rm -rf $C
  t0=$($PY -c "print($f0/30)"); t1=$($PY -c "print($f1/30)")
  ${=B} -b --factory-startup --python scene.py -- --anim "$t0:$t1:film" --res 1.0 --samples 32 --dir $C > out/chunks/c_$f0.log 2>&1
  for f in $C/f_*.png; do j=$((10#$(basename $f .png | cut -c3-))); mv $f $OUT/$(printf "f_%04d.png" $((f0 + j + 23))); done
  echo "chunk $f0..$f1 done: $(ls $OUT | wc -l | tr -d ' ') frames"
  /bin/rm -rf $C
done
echo "all done: $(ls $OUT | wc -l | tr -d ' ') frames"
