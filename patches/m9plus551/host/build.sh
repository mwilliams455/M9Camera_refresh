#!/usr/bin/env bash
# build.sh SOURCE_TREE OUT COMPILER [FLAGS...]: the check of the M9+ range step (range_host.cpp), with the app's own flags for numbers.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); cpp=$(realpath "$1")/app/src/main/cpp; out=$2; shift 2
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
# The range step uses spread() from the top of m9steps492.inc; the rest of that file needs the whole colour library.
sed '/^\/\/ -*  *lens shading$/,$d' "$cpp/m9steps492.inc" > "$work/spread.inc"
grep -q 'void spread(' "$work/spread.inc"
printf '}\n' >> "$work/spread.inc"
"$@" -O3 -ffp-contract=off -fno-fast-math -std=c++17 -Wall -Wextra -Werror -DSTEPS='"spread.inc"' -I"$work" -I"$cpp" "$here/range_host.cpp" -o "$out" -lpthread
