#!/usr/bin/env bash
# M9STEPS492 exactness build. Usage: build.sh PROGRAM.cpp SOURCE_TREE OUT COMPILER [extra flags...]
set -euo pipefail
LINK=${LINK:-}
program=$1; src=$2; out=$3; cxx=$4; shift 4
main=$(realpath "$program")
cpp=$src/app/src/main/cpp; ct=$cpp/colourtrial1c
stub=$(mktemp -d); mkdir -p "$stub/android"
cat > "$stub/android/bitmap.h" <<'H'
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
jinc=$(dirname "$(dirname "$(readlink -f "$(which javac)")")")/include
flags=(-std=c++17 -O3 -pthread -fopenmp -ffp-contract=off -fno-fast-math -I"$stub" -I"$jinc" -I"$jinc/linux" -I"$cpp" -I"$ct/upstream/include")
jobs=()
for file in "$main" "$cpp/m9noisecancel1b.cpp" "$ct/reconstruct.cpp" "$ct/phase_noise.cpp" "$ct/phase_noise_gpu.cpp" "$ct/chroma.cpp" "$ct/upstream/amaze.cc" "$ct/amaze_tiles492.cc" "$ct/upstream/border.cc"; do
  "$cxx" "${flags[@]}" "$@" -c "$file" -o "$stub/$(basename "$file").o" 2> "$stub/$(basename "$file").log" & jobs+=($!)
done
for job in "${jobs[@]}"; do wait "$job" || { grep -h -A3 "error" "$stub"/*.log >&2; exit 1; }; done
"$cxx" "${flags[@]}" "$@" "$stub"/*.o $LINK -o "$out"
rm -rf "$stub"
