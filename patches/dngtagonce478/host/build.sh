#!/usr/bin/env bash
# DNGTAGONCE478 host check: build the app's native DNG creator twice, with the 4.78 writer and
# with the 4.77 writer recovered from this stage's patch, write the same synthetic DNGs with
# each, and compare them.
#   build.sh SOURCE_TREE WORK_DIR
set -euo pipefail
src=$(cd "$1" && pwd)
work=$(mkdir -p "$2" && cd "$2" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
patch_file="$here/../source.patch"
jdk=$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")
cpp="$src/app/src/main/cpp"
header=app/src/main/cpp/deps/tiny_dng_writer.h
grep -q 'DNGTAGONCE478' "$cpp/deps/tiny_dng_writer.h"

mkdir -p "$work/stub/android"
cat > "$work/stub/android/log.h" <<'H'
#pragma once
#define ANDROID_LOG_DEBUG 3
#define ANDROID_LOG_ERROR 6
#define __android_log_print(prio, tag, ...) ((void)(prio), (void)(tag), 0)
H

build() {  # build NAME HEADER
    local tree="$work/$1/cpp"
    rm -rf "$work/$1"; mkdir -p "$tree/deps" "$work/$1/out"
    cp "$cpp/dngCreator.cpp" "$cpp/dngCreator.h" "$tree/"
    cp "$cpp/deps/archive.h" "$cpp/deps/archive_entry.h" "$tree/deps/"
    cp "$2" "$tree/deps/tiny_dng_writer.h"
    g++ -std=c++17 -O1 -w -I "$work/stub" -I "$jdk/include" -I "$jdk/include/linux" -I "$tree" -I "$tree/deps" \
        "$here/dng_tag_once478.cpp" -ldl -o "$work/$1/dng_tag_once478"
    "$work/$1/dng_tag_once478" write "$work/$1/out"
}

# The 4.77 writer: this stage's header change, reversed.
old=$(mktemp -d)
trap 'rm -rf "$old"' EXIT
mkdir -p "$old/$(dirname $header)"
cp "$cpp/deps/tiny_dng_writer.h" "$old/$header"
(cd "$old" && git apply -R --include="$header" "$patch_file")
! grep -q 'DNGTAGONCE478' "$old/$header"

build new "$cpp/deps/tiny_dng_writer.h"
build old "$old/$header"
"$work/new/dng_tag_once478" check "$work/new/out" "$work/old/out"
