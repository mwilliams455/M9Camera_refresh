#!/usr/bin/env bash
# M9BESIDE509: builds beside509.cpp. Usage: build.sh SOURCE_TREE OUT COMPILER [flags...]
# REAL_GPU=1 links the OpenGL ES filter; otherwise the program's stand-in takes its place.
set -euo pipefail
src=$1; out=$2; cxx=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd); cpp=$src/app/src/main/cpp; ct=$cpp/colourtrial1c
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir -p "$work/stub/android"
cat > "$work/stub/android/bitmap.h" <<'H'
#pragma once
#include <jni.h>
#include <cstdint>
#define ANDROID_BITMAP_FORMAT_RGBA_8888 1
#define ANDROID_BITMAP_RESULT_SUCCESS 0
struct AndroidBitmapInfo {uint32_t width,height,stride;int32_t format;uint32_t flags;};
inline int AndroidBitmap_getInfo(JNIEnv*,jobject,AndroidBitmapInfo*){return -1;}
inline int AndroidBitmap_lockPixels(JNIEnv*,jobject,void**){return -1;}
inline int AndroidBitmap_unlockPixels(JNIEnv*,jobject){return 0;}
H
jinc=$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")/include
flags=(-std=c++17 -O3 -pthread -fopenmp -ffp-contract=off -fno-fast-math -I"$work/stub" -I"$jinc" -I"$jinc/linux" -I"$cpp" -I"$ct/upstream/include")
gpu=(-Dphase_noise_gpu492=phase_noise_gpu492_gl); main=(); libs=()
if [ -n "${REAL_GPU:-}" ]; then gpu=(-DM9_GPU476_HOST_EGL); main=(-DREAL_GPU); libs=(-lEGL -lGLESv2); fi
one() { local name; name=$(basename "${@: -1}"); "$cxx" "${flags[@]}" "$@" -o "$work/$name.o" 2> "$work/$name.log" || { grep -A4 error "$work/$name.log" >&2; return 1; }; }
jobs=()
one "$@" "${main[@]}" -c "$here/beside509.cpp" & jobs+=($!)
one "$@" -DM9_OVERLAP492_HOST -c "$ct/reconstruct.cpp" & jobs+=($!)
one "$@" "${gpu[@]}" -c "$ct/phase_noise_gpu.cpp" & jobs+=($!)
for file in "$cpp/m9noisecancel1b.cpp" "$ct/phase_noise.cpp" "$ct/chroma.cpp" "$ct/upstream/amaze.cc" "$ct/amaze_tiles492.cc" "$ct/upstream/border.cc"; do
  one "$@" -c "$file" & jobs+=($!)
done
for job in "${jobs[@]}"; do wait "$job"; done
"$cxx" "${flags[@]}" "$@" "$work"/*.o "${libs[@]}" -o "$out"
