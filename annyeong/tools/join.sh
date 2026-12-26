#!/bin/bash
# cache/f/00-13.mkv run straight through the turning point, because an hourglass cannot be mirrored; then parts 09-00 again, last to first and frame-reversed -> out/. That return is never stored, only streamed.
set -e -o pipefail; cd "$(dirname "$0")/.."; mkdir -p cache/md5 out
R="ffmpeg -nostdin -v error -y"; C="-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart"
feed(){ for i in cache/f/0[0-9].mkv cache/f/1[0-3].mkv; do n=$(basename $i .mkv); $R -i $i -pix_fmt rgb24 -f rawvideo pipe:1 -pix_fmt rgb24 -f framemd5 cache/md5/a$n; done
 for i in $(ls -r cache/f/0[0-9].mkv); do n=$(basename $i .mkv); $R -i $i -vf reverse -pix_fmt rgb24 -f rawvideo pipe:1 -vf reverse -pix_fmt rgb24 -f framemd5 cache/md5/b$n; done }
feed | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 60 -i - -i out/annyeong.wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv" -c:v libx264 -preset medium -crf 17 -x264-params aq-mode=3 $C -c:a aac -b:a 256k -t 64 out/annyeong.mp4
ffmpeg -nostdin -v error -y -i out/annyeong.mp4 -vf "fps=30,scale=720:1280:flags=area" -c:v libx264 -preset medium -crf 25 $C -c:a aac -b:a 160k out/preview.mp4
