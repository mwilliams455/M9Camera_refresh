#!/usr/bin/env bash
# MONORUNS491 exactness build. Usage: build.sh SOURCE_TREE OUT_BINARY COMPILER [extra flags...]
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
jinc=$(dirname "$(dirname "$(readlink -f "$(which javac)")")")/include
"$cxx" -std=c++17 -O3 -pthread -ffp-contract=off -fno-fast-math "$@" -I"$jinc" -I"$jinc/linux" \
  -I"$here/../../../scripts/ci/golden/host-include" -I"$here" \
  "$here/exact491.cpp" "$src/app/src/main/cpp/monochrom/monocolor_jni.cpp" -o "$out"
