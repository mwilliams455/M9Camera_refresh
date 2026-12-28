#!/usr/bin/env bash
# M10-R golden render check: render the golden scenes through the M10-R photo render of a
# reconstructed source tree and compare every output pixel, and the white balance each case
# takes, with expected-m10r.json. A second test renders a colour grid through the exposure meter's and
# the live view's contexts and compares them with the "meter" and "liveView" pins in the same file.
#   run_m10r.sh SOURCE_TREE OPENCV_JAVA_SO REPORT_DIR
# REPORT_DIR receives the test report, what this run produced (actual.json, actual-meter.json) and small previews
# (PPM). Fails if the check did not run, if any render differs from the pinned value, or if a
# render is not repeatable or does not react to a one-bit RAW change.
set -euo pipefail
tree=$(realpath "$1"); opencv=$(realpath "$2"); report=$3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$report/preview"
report=$(realpath "$report")
natives=$(mktemp -d)
bash "$here/build_m10r_natives.sh" "$tree" "$natives"
cp "$opencv" "$natives/libopencv_java4.so"

test_dir="$tree/app/src/test/java/com/particlesdevs/photoncamera/golden"
mkdir -p "$test_dir"
# The M10-R test shares the M9 check's scenes and camera calibration.
cp "$here/M9GoldenRenderTest.java" "$here/M9GoldenLookCases.java" "$here/M10RGoldenRenderTest.java" "$test_dir/"
# 5.26 and later: a lens matched to another one.
if [ -f "$tree/app/src/main/java/com/particlesdevs/photoncamera/lens/LensMatch526.java" ]; then
    mkdir -p "$test_dir/../lens"
    cp "$here/LensMatchGolden526.java" "$test_dir/../lens/"
fi

xml="$tree/app/build/test-results/testDebugUnitTest/TEST-com.particlesdevs.photoncamera.golden.M10RGoldenRenderTest.xml"
# As run.sh: later attempts fetch Robolectric's Android runtime from Google's mirror of Maven Central.
mirror=-Drobolectric.dependency.repo.url=https://maven-central.storage-download.googleapis.com/maven2
tool_options=${JAVA_TOOL_OPTIONS:-}
for attempt in 1 2 3; do
    rm -f "$xml"
    if (cd "$tree" && M10R_GOLDEN_NATIVES="$natives" LD_LIBRARY_PATH="$natives${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
            M10R_GOLDEN_EXPECTED="$here/expected-m10r.json" M10R_GOLDEN_RECORD="$report/actual.json" \
            M9_GOLDEN_PREVIEW="$report/preview" JAVA_TOOL_OPTIONS="$tool_options" \
            bash gradlew --init-script "$here/test-heap.gradle" :app:testDebugUnitTest --tests '*M10RGoldenRenderTest' \
                --no-daemon --max-workers=2); then
        break
    fi
    if [ -f "$xml" ] && ! grep -q 'Failed to fetch maven artifact' "$xml"; then
        break
    fi
    if [ "$attempt" = 3 ]; then
        echo "M10-R golden render check could not be built, or Robolectric could not download its Android runtime"
        exit 1
    fi
    echo "M10-R golden render check did not run (attempt $attempt); retrying in 60 s with Google's Maven Central mirror"
    tool_options="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }$mirror"
    sleep 60
done
cp "$xml" "$report/"
python3 - "$xml" <<'PY'
import sys, xml.etree.ElementTree as ET
suite = ET.parse(sys.argv[1]).getroot()
out = suite.find('system-out')
for line in (out.text if out is not None and out.text else '').splitlines():
    if line.startswith('M10RGOLDENRENDER'):
        print(line)
counts = {k: int(suite.attrib[k]) for k in ('tests', 'failures', 'errors', 'skipped')}
print('M10-R golden render check:', counts)
for case in suite.iter('testcase'):
    for kind in ('failure', 'error', 'skipped'):
        node = case.find(kind)
        if node is not None:
            print(kind + ':', node.get('message') or '')
if counts != {'tests': 5, 'failures': 0, 'errors': 0, 'skipped': 0}:
    sys.exit('M10-R golden render check failed or did not run')
PY
