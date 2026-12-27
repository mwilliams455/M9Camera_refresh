#!/usr/bin/env bash
# Build the M9 colour, Monochrom and sharpness native libraries for the Linux host, for the
# golden-render harness (M9GoldenRenderTest). Same sources and photographic compiler flags as the
# app (-O3 -ffp-contract=off -fno-fast-math), x86-64 baseline only, so results do not depend on
# the CPU (-march=x86-64: the GCC of GitHub's Ubuntu 26.04 image targets x86-64-v3 by default).
# The Android bitmap API is provided by bitmap_host.cpp, RAW memory by allocator_host.cpp. GPUNOISE476: phase_noise_gpu.cpp is built
# without its EGL path here, so the golden render always uses the processor filter. With M9_GOLDEN_GPU set it is
# built with it, for M9GoldenGpuTest.
#   build_natives.sh SOURCE_TREE OPENCV_JAVA_SO OUT_DIR
set -euo pipefail
src=$(realpath "$1"); opencv=$(realpath "$2"); out=$3
here=$(cd "$(dirname "$0")" && pwd)
cpp="$src/app/src/main/cpp"
jinc="${JAVA_HOME:?JAVA_HOME must point at a JDK}/include"
mkdir -p "$out"
flags=(-march=x86-64 -O3 -ffp-contract=off -fno-fast-math -fPIC -std=c++17 -I"$here/host-include" -I"$jinc" -I"$jinc/linux")
g++ "${flags[@]}" -c "$here/bitmap_host.cpp" -o "$out/bitmap_host.o"
gpu=(); gpu_libs=()
if [ -n "${M9_GOLDEN_GPU:-}" ]; then
    gpu=(-DM9_GPU476_HOST_EGL "$cpp/colourtrial1c/amaze_tiles492.cc"); gpu_libs=(-lEGL -lGLESv2)
fi
g++ "${flags[@]}" -fopenmp -I"$cpp/colourtrial1c/upstream/include" -shared -o "$out/libm9color.so" "${gpu[@]}" \
    "$cpp/m9color_jni.cpp" "$cpp/m9detail1h.cpp" "$cpp/m9detail1h_rb.cpp" "$cpp/m9detail1h_guard.cpp" \
    "$cpp/m9noisecancel1b.cpp" "$cpp/colourtrial1c/reconstruct.cpp" "$cpp/colourtrial1c/phase_noise.cpp" \
    "$cpp/colourtrial1c/chroma.cpp" "$cpp/colourtrial1c/upstream/amaze.cc" "$cpp/colourtrial1c/upstream/border.cc" \
    $(test -f "$cpp/colourtrial1c/phase_noise_gpu.cpp" && echo "$cpp/colourtrial1c/phase_noise_gpu.cpp") \
    $(test -f "$cpp/colourspeckle515/jni.cpp" && echo "$cpp/colourspeckle515/jni.cpp") \
    "$out/bitmap_host.o" -lpthread "${gpu_libs[@]}"
g++ "${flags[@]}" -shared -o "$out/libmonocolor.so" "$cpp/monochrom/monocolor_jni.cpp" "$out/bitmap_host.o" -lpthread
g++ "${flags[@]}" -I"$cpp" -shared -o "$out/libm9sharpness.so" "$cpp/m9_sharpness.cpp" "$out/bitmap_host.o" -lpthread
g++ "${flags[@]}" -shared -o "$out/liballocator.so" "$here/allocator_host.cpp"
cp "$opencv" "$out/libopencv_java4.so"
rm -f "$out/bitmap_host.o"
ls -la "$out"
