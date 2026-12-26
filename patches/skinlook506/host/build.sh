#!/usr/bin/env bash
# M10RSKINLOOK506 check build. Usage: build.sh SOURCE_TREE OUT_BINARY COMPILER [extra flags...]
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
m10r=$src/app/src/main/cpp/m10r
jinc=$(dirname "$(dirname "$(readlink -f "$(which javac)")")")/include
"$cxx" -std=c++17 -O3 -pthread -ffp-contract=off -fno-fast-math "$@" -I"$jinc" -I"$jinc/linux" -I"$m10r" \
  "$here/exact506.cpp" "$m10r/m10rSkinLook506.cpp" -o "$out"
