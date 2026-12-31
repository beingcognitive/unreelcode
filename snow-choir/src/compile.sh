#!/bin/sh
set -eu
src=$(dirname "$0")
c++ -Ibuild -std=c++17 -O3 -ffast-math -pthread "$src/midnight.cpp" -o build/film
c++ -Ibuild -std=c++17 -O2 -ffast-math -pthread "$src/contacts.cpp" -o build/contacts
build/contacts
c++ -Ibuild -std=c++17 -O3 -ffast-math -pthread "$src/seam.cpp" -o build/seam
build/seam
c++ -Ibuild -std=c++17 -O3 -ffast-math -pthread "$src/balance.cpp" -o build/balance
build/balance
c++ -Ibuild -std=c++17 -O3 -ffast-math -pthread "$src/tracking.cpp" -o build/tracking
build/tracking
