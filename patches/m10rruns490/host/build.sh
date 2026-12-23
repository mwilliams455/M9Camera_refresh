#!/usr/bin/env bash
# M10RRUNS490 exactness build. Usage: build.sh SOURCE_TREE OUT_BINARY COMPILER [extra flags...]
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
m10r=$src/app/src/main/cpp/m10r; amaze=$m10r/amaze1a
jinc=$(dirname "$(dirname "$(readlink -f "$(which javac)")")")/include
new=(); [ -f "$m10r/m10rColourRuns490.h" ] && new=(-DM10RRUNS490)
"$cxx" -std=c++17 -O3 -pthread -ffp-contract=off -fno-fast-math "$@" "${new[@]}" -I"$jinc" -I"$jinc/linux" \
  -I"$m10r" -I"$amaze" -I"$amaze/upstream/include" \
  "$here/exact490.cpp" "$m10r/m10rExposurePrep1E.cpp" "$m10r/m10rColour3I.cpp" "$here/saturation490.cpp" \
  "$amaze/jni.cpp" "$amaze/upstream/amaze_m10r_fix1.cc" "$amaze/upstream/border.cc" -o "$out"
