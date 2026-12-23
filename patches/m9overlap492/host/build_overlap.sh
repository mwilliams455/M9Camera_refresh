#!/usr/bin/env bash
# M9OVERLAP492: builds overlap492.cpp. Usage: build_overlap.sh SOURCE_TREE OUT COMPILER [flags...]
# REAL_GPU=1 links the OpenGL ES filter; otherwise the program's stand-in takes its place.
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd); ct=$src/app/src/main/cpp/colourtrial1c
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
flags=(-std=c++17 -O3 -pthread -fopenmp -ffp-contract=off -fno-fast-math -I"$ct/upstream/include")
gpu=(-Dphase_noise_gpu492=phase_noise_gpu492_gl); main=(); libs=()
if [ -n "${REAL_GPU:-}" ]; then gpu=(-DM9_GPU476_HOST_EGL); main=(-DREAL_GPU); libs=(-lEGL -lGLESv2); fi
one() { "$cxx" "${flags[@]}" "$@" 2> "$work/$(basename "${@: -1}").log" || { grep -A4 error "$work/$(basename "${@: -1}").log" >&2; return 1; }; }
jobs=()
one "$@" "${main[@]}" -c "$here/overlap492.cpp" -o "$work/main.o" & jobs+=($!)
one "$@" -DM9_OVERLAP492_HOST -c "$ct/reconstruct.cpp" -o "$work/reconstruct.o" & jobs+=($!)
one "$@" "${gpu[@]}" -c "$ct/phase_noise_gpu.cpp" -o "$work/gpu.o" & jobs+=($!)
one "$@" -c "$ct/phase_noise.cpp" -o "$work/noise.o" & jobs+=($!)
one "$@" -c "$ct/upstream/amaze.cc" -o "$work/amaze.o" & jobs+=($!)
one "$@" -c "$ct/amaze_tiles492.cc" -o "$work/tiles.o" & jobs+=($!)
one "$@" -c "$ct/upstream/border.cc" -o "$work/border.o" & jobs+=($!)
for job in "${jobs[@]}"; do wait "$job"; done
"$cxx" "${flags[@]}" "$@" "$work"/*.o "${libs[@]}" -o "$out"
