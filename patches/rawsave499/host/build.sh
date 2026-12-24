#!/usr/bin/env bash
# build.sh SOURCE_TREE OUTPUT CXX [FLAGS...]: the check of patches/rawsave499/host with that tree's DNG writer.
set -euo pipefail
tree=$(cd "$1" && pwd) out=$2 cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
jdk=$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")
cpp="$tree/app/src/main/cpp"
grep -q RAWSAVE499 "$cpp/deps/tiny_dng_writer.h"
"$cxx" -std=c++17 -O2 -w "$@" -I "$here/../../exactperf1a/host/stub" -I "$jdk/include" -I "$jdk/include/linux" \
    -I "$cpp" -I "$cpp/deps" "$here/around499.cpp" -ldl -o "$out"
