#!/bin/sh
set -eu
name=JingleBells
ffmpeg -nostdin -loglevel error -y -i "$name-OneTake.mp4" -c:v libx264 -profile:v high -crf 21 -maxrate 6000k -bufsize 9000k -threads 6 -preset medium \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart "$name-OneTake-Share.mp4"
python3 src/verify.py "$name-OneTake-Share.mp4"
