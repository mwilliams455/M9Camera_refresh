#!/usr/bin/env bash
# build.sh SOURCE_TREE OUTPUT CXX [FLAGS...]: the check of patches/monojpeg498/host against that tree's encoder.
set -euo pipefail
tree=$1 out=$2 cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd)
"$cxx" -std=c++17 -O2 "$@" -I "$tree/app/src/main/cpp/monochrom" "$here/exact498.cpp" -o "$out"
