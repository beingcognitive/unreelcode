#!/bin/sh
# The 52.4 s film. The image pass resumes when the inputs match.
set -eu
cd "$(dirname "$0")"
export WIDTH=${WIDTH:-1080} FPS=${FPS:-60} JOBS=${JOBS:-5} MOCHI=mixed COSTUME=winter LOOK=${LOOK:-6}
export OPENING=${OPENING:-8} YEAR=${YEAR:-2}
mkdir -p build
python3 src/score.py
python3 src/verify.py
sh src/compile.sh
python3 src/encode.py
python3 src/release.py
if [ "$WIDTH" = "1080" ] && [ "$FPS" = "60" ]; then
    sh src/share.sh
    python3 src/cover.py
fi
