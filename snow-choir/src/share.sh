#!/bin/sh
# Only run after composing the 60 fps English master.
set -eu
cd "$(dirname "$0")/.."
python3 src/excerpts.py
python3 src/delivery.py
