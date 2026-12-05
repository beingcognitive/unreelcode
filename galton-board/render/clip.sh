#!/bin/zsh
# render one shot in fresh Blender sessions of 40 frames: clip.sh <rec> <cam> <first> <last> <outdir> <samples> ["extra scene.py args"]
# Frames that exist are skipped. BLENDER can carry a prefix (final.sh puts a GPU lock in front of it); RES is the resolution scale.
cd "$(dirname "$0")/.."
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
for a in $(seq $3 40 $(($4 - 1))); do
  b=$((a + 40)); [ $b -gt $4 ] && b=$4
  ${=B} -b --factory-startup --python render/scene.py -- --rec $1 --cam $2 --res ${RES:-1.0} --samples $6 --seq $a --end $b --out $5 ${=7} 2>&1 | grep -E "Error|Traceback" 
done
ffmpeg -y -loglevel error -framerate 30 -start_number $3 -i $5/%05d.png -c:v libx264 -pix_fmt yuv420p -crf 14 $5.mp4 && echo done $5.mp4
