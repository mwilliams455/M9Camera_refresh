#!/usr/bin/env bash
# GPUNOISE476: the GPU RAW noise filter must give exactly the processor filter's samples.
#   run.sh SOURCE_TREE REPORT_DIR
# Builds selftest.cpp with the tree's phase_noise.cpp and phase_noise_gpu.cpp (the latter with its
# EGL path on), then runs it on Mesa's software GPU (llvmpipe, OpenGL ES 3.2) without a display.
# It also imitates a GPU whose every division and exp() is off by the most OpenGL ES allows.
# Needs libegl-dev, libgles-dev and libegl-mesa0. Fails on any differing sample, or if the
# shader could not run at all.
set -euo pipefail
tree=$(realpath "$1"); report=$2
here=$(cd "$(dirname "$0")" && pwd)
ct="$tree/app/src/main/cpp/colourtrial1c"
mkdir -p "$report"
work=$(mktemp -d)
g++ -O3 -ffp-contract=off -fno-fast-math -std=c++17 -fopenmp -DM9_GPU476_HOST_EGL \
    "$here/selftest.cpp" "$ct/phase_noise.cpp" "$ct/phase_noise_gpu.cpp" -lEGL -lGLESv2 -o "$work/selftest"
EGL_PLATFORM=surfaceless "$work/selftest" --require-gpu | tee "$report/gpu-noise-476.txt"
