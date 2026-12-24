#!/bin/sh
set -eu
c++ -Ibuild -std=c++17 -O3 -ffast-math -pthread src/mochi.cpp -o build/mochi
