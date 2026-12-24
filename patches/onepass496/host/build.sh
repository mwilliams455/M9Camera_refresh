#!/usr/bin/env bash
# M10RONEPASS496 exactness build. Usage: build.sh SOURCE_TREE OUT_BINARY COMPILER [extra flags...]
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
m10r=$src/app/src/main/cpp/m10r; amaze=$m10r/amaze1a
jinc=$(dirname "$(dirname "$(readlink -f "$(which javac)")")")/include
"$cxx" -std=c++17 -O2 -pthread -ffp-contract=off -fno-fast-math "$@" -I"$jinc" -I"$jinc/linux" \
  -I"${BITMAP_HEADER:-$here/../../../scripts/ci/golden/host-include}" -I"$m10r" -I"$amaze" -I"$amaze/upstream/include" \
  "$here/exact496.cpp" "$amaze/develop496_jni.cpp" \
  "$amaze/upstream/amaze_m10r_fix1.cc" "$amaze/upstream/border.cc" -o "$out"
