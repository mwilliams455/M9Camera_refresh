#!/usr/bin/env bash
# COLOURSPECKLE515 check build. Usage: build.sh SOURCE_TREE OUT_BINARY COMPILER [extra flags...]
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
"$cxx" -std=c++17 -O3 -pthread -ffp-contract=off -fno-fast-math "$@" -I"$src/app/src/main/cpp/colourspeckle515" \
  "$here/speckle515.cpp" -o "$out"
