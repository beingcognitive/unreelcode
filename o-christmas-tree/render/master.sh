#!/bin/zsh
# The master: compose_wish.py's out/final_raw.mp4 -> out/final.mp4. The picture is copied untouched; the sound gets a
# two-pass ffmpeg loudnorm to -14 LUFS integrated (true-peak ceiling -1.5 dBTP, linear mode), then AAC 192 kb/s.
cd "$(dirname "$0")/.."
R=${1:-out/final_raw.mp4}; O=${2:-out/final.mp4}
J=$(ffmpeg -hide_banner -i $R -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
gv() { echo "$J" | grep "\"$1\"" | sed -E 's/.*: "(-?[0-9.]+)".*/\1/'; }
ffmpeg -v error -y -i $R -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(gv input_i):measured_TP=$(gv input_tp):measured_LRA=$(gv input_lra):measured_thresh=$(gv input_thresh):offset=$(gv target_offset):linear=true" -ar 48000 -c:a aac -b:a 192k $O
ffmpeg -hide_banner -i $O -af loudnorm=print_format=summary -f null - 2>&1 | grep -E 'Input Integrated|Input True Peak'
