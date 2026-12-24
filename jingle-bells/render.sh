#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
python3 src/score.py
python3 src/check_pitch.py
sh src/compile.sh
python3 src/check_sync.py
sh src/encode.sh
sh src/share.sh
