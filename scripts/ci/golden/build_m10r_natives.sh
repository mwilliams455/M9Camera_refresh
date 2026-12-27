#!/usr/bin/env bash
# Build the M10-R native libraries for the Linux host, for the M10-R golden render
# (M10RGoldenRenderTest). Same sources, targets and photographic compiler flags as
# app/src/main/cpp/m10r/CMakeLists.txt, x86-64 baseline only, so results do not depend on the
# CPU. The Android bitmap API is provided by bitmap_host.cpp.
#   build_m10r_natives.sh SOURCE_TREE OUT_DIR
set -euo pipefail
src=$(realpath "$1"); out=$2
here=$(cd "$(dirname "$0")" && pwd)
m10r="$src/app/src/main/cpp/m10r"
jinc="${JAVA_HOME:?JAVA_HOME must point at a JDK}/include"
mkdir -p "$out"
base=(-march=x86-64 -ffp-contract=off -fno-fast-math -fPIC -std=c++17 -pthread -I"$here/host-include" -I"$jinc" -I"$jinc/linux")
g++ -O3 "${base[@]}" -c "$here/bitmap_host.cpp" -o "$out/bitmap_host.o"
lib() { local name=$1 opt=$2; shift 2; g++ "$opt" "${base[@]}" -shared -o "$out/lib$name.so" "$@" "$out/bitmap_host.o"; }
skinlook=(); [ -f "$m10r/m10rSkinLook506.cpp" ] && skinlook=("$m10r/m10rSkinLook506.cpp")
speckle=(); [ -f "$m10r/../colourspeckle515/jni.cpp" ] && speckle=("$m10r/../colourspeckle515/jni.cpp")
lib m10rjpeg170 -O3 "$m10r/m10rRender.cpp" "$m10r/m10rExposure1B.cpp" "${skinlook[@]}" "${speckle[@]}"
lib m10rcolour3h -O3 "$m10r/m10rColour3H.cpp"
lib m10rcolour3i -O3 "$m10r/m10rColour3I.cpp"
lib m10rsaturation159 -O3 -DM10R_SATURATION_TILES_ONLY "$m10r/m10rRender.cpp" "$m10r/m10rColour3H.cpp" "$m10r/m10rColour3I.cpp"
lib m10rtungsten3j -O3 "$m10r/m10rTungsten3J.cpp"
lib m10rexposureprep -O3 "$m10r/m10rExposurePrep1E.cpp"
lib m10rfirmwareshadow -O3 "$m10r/mfmshadow2r/jni.cpp" "$m10r/mfmshadow2r/firmware_metering.cpp" \
    "$m10r/mfmshadow2r/m10r_metering.cpp" "$m10r/mfmshadow2r/m10r_statistics.cpp"
lib m10rperspective175 -O3 "$m10r/m10rPerspectiveJpeg.cpp"
onepass=(); [ -f "$m10r/amaze1a/develop496_jni.cpp" ] && onepass=("$m10r/amaze1a/develop496_jni.cpp")
lib m10ramaze -O2 -I"$m10r/amaze1a/upstream/include" "$m10r/amaze1a/jni.cpp" "${onepass[@]}" \
    "$m10r/amaze1a/upstream/amaze_m10r_fix1.cc" "$m10r/amaze1a/upstream/border.cc"
rm -f "$out/bitmap_host.o"
ls -la "$out"
