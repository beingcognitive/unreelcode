#!/bin/sh
# Twelve pieces, two at a time with three workers each: a worker needs about 650 MB,
# and more of them push an 18 GB machine into swap. Finished pieces stay in build/pieces, so a run
# that is cut short carries on where it stopped. After changing the picture,
# empty build/pieces first.
set -eu
name=JingleBells;d=build/pieces;mkdir -p $d
piece(){
  out=$d/$(printf %04d $1).mp4;[ -f "$out" ]&&return 0
  build/mochi 1080 $1 $(($1+138)) 3 </dev/null | ffmpeg -loglevel error -progress $out.txt -y \
    -f rawvideo -pix_fmt rgb24 -s 1080x1920 -framerate 30 -i pipe:0 \
    -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' \
    -c:v libx264 -profile:v high -crf 16 -preset medium -threads 4 \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv "$out.part.mp4"
  n=$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$out.part.mp4")
  [ "$n" = 138 ]&&mv -f "$out.part.mp4" "$out"&&echo "piece $1 done $(date +%T)"
}
lane(){ for k in 0 1 2 3 4 5;do piece $((138*(2*k+$1)));done; }
lane 0 & a=$!;lane 1 & b=$!
wait $a;wait $b
for k in 0 1 2 3 4 5 6 7 8 9 10 11;do echo "file '$(printf %04d $((138*k))).mp4'";done > $d/list
ffmpeg -nostdin -loglevel error -y -f concat -safe 0 -i $d/list -i "build/$name.wav" -map 0:v -map 1:a -c:v copy \
    -c:a aac -b:a 320k -ar 48000 -t 55.2 -movflags +faststart -metadata title="Mochi Pop | Jingle Bells (One Take)" "$name-OneTake.mp4"
python3 src/verify.py "$name-OneTake.mp4"
