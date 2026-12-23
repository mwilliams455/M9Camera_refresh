#!/usr/bin/env bash
# Build OpenCV 4.13.0 (the version the app bundles) for the Linux host: core, imgproc and the
# Java bindings in one static JNI library, for the golden-render harness. SIMD is fixed at the
# x86-64 SSE2 baseline with no runtime dispatch, and IPP, OpenCL and threading backends are off,
# so every machine runs the same code and produces the same pixels. CPU_BASELINE only adds
# instructions, so -march=x86-64 is needed too: the GCC of GitHub's Ubuntu 26.04 image targets
# x86-64-v3 by default, whose fused multiply-adds round INTER_AREA resizes differently.
#   build_opencv.sh OUT_DIR [WORK_DIR]
# Writes OUT_DIR/libopencv_java4130.so and OUT_DIR/BUILD_INFO.txt. Does nothing if the library
# is already there (CI restores OUT_DIR from its cache). Needs git, cmake, a JDK and ant.
set -euo pipefail
out=$1
work=${2:-$(mktemp -d)}
version=4.13.0
lib="$out/libopencv_java4130.so"
if [ -f "$lib" ]; then
    echo "OpenCV $version host library already built: $lib"
    exit 0
fi
mkdir -p "$out" "$work"
if [ ! -d "$work/src/.git" ]; then
    git clone -q --depth 1 --branch "$version" https://github.com/opencv/opencv "$work/src"
fi
cmake -S "$work/src" -B "$work/build" -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_LIST=core,imgproc,java -DBUILD_SHARED_LIBS=OFF -DBUILD_JAVA=ON -DBUILD_opencv_java=ON \
    -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_opencv_apps=OFF -DBUILD_DOCS=OFF \
    -DWITH_IPP=OFF -DWITH_ITT=OFF -DWITH_OPENCL=OFF -DWITH_TBB=OFF -DWITH_OPENMP=OFF -DWITH_EIGEN=OFF \
    -DWITH_LAPACK=OFF -DWITH_PROTOBUF=OFF -DWITH_ADE=OFF -DWITH_FFMPEG=OFF -DWITH_GTK=OFF -DWITH_QT=OFF \
    -DWITH_VTK=OFF -DWITH_JPEG=OFF -DWITH_PNG=OFF -DWITH_TIFF=OFF -DWITH_WEBP=OFF -DWITH_OPENJPEG=OFF \
    -DWITH_JASPER=OFF -DWITH_OPENEXR=OFF -DWITH_IMGCODEC_HDR=OFF \
    -DCMAKE_C_FLAGS=-march=x86-64 -DCMAKE_CXX_FLAGS=-march=x86-64 -DCPU_BASELINE=SSE2 -DCPU_DISPATCH= > "$work/cmake.log"
if ! grep -qE 'Java wrappers: +YES' "$work/cmake.log"; then
    # OpenCV's JNI detection needs a full JDK (with AWT), not a headless one, plus ant.
    grep -E 'JNI|ant:|Java' "$work/cmake.log" >&2
    echo "OpenCV Java bindings are not configured; see $work/cmake.log" >&2
    exit 1
fi
cmake --build "$work/build" --target opencv_java -j "$(nproc)" > "$work/build.log"
cp "$work/build/lib/libopencv_java4130.so" "$lib"
{
    echo "OpenCV $version ($(git -C "$work/src" rev-parse HEAD))"
    echo "modules: core imgproc java; -march=x86-64; CPU_BASELINE=SSE2; CPU_DISPATCH none"
    echo "compiler: $(c++ --version | head -1)"
    echo "sha256: $(sha256sum "$lib" | cut -d' ' -f1)"
} > "$out/BUILD_INFO.txt"
cat "$out/BUILD_INFO.txt"
