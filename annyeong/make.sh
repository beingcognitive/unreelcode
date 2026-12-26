#!/bin/bash
# The whole film: footsteps -> music -> 14 lossless parts (three at a time) -> the film -> checks -> the browser page.
set -e -o pipefail; cd "$(dirname "$0")"; mkdir -p cache/f out
node tools/steps.mjs; python3 src/music.py out/annyeong.wav src/steps.txt 0.66
seq 0 13 | xargs -P3 -I{} sh -c '
  n=$(printf %02d {}); o=cache/f/$n.mkv; [ -f $o ] && exit 0
  node tools/shoot.mjs film $(({}*160)) $(({}*160+159)) cache/f/tmp-$n.mkv && mv cache/f/tmp-$n.mkv $o'
tools/join.sh; python3 tools/verify.py; python3 src/build.py
