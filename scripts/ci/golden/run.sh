#!/usr/bin/env bash
# Golden render check: render the golden scenes through the M9 colour and Monochrom production
# cores of a reconstructed source tree and compare every output pixel with expected.json.
#   run.sh SOURCE_TREE OPENCV_JAVA_SO REPORT_DIR
# REPORT_DIR receives the test report, the hashes this run produced (actual.json) and small
# previews (PPM). Fails if the check did not run, if any render differs from the pinned value,
# or if a render is not repeatable or does not react to a one-bit RAW change.
# With M9_GOLDEN_GPU=1 it renders the M9 photos with a noise profile through the GPU route instead (M9GoldenGpuTest).
set -euo pipefail
test=M9GoldenRenderTest; [ -z "${M9_GOLDEN_GPU:-}" ] || test=M9GoldenGpuTest
tree=$(realpath "$1"); opencv=$(realpath "$2"); report=$3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$report/preview"
report=$(realpath "$report")
natives=$(mktemp -d)
bash "$here/build_natives.sh" "$tree" "$opencv" "$natives"

test_dir="$tree/app/src/test/java/com/particlesdevs/photoncamera/golden"
mkdir -p "$test_dir"
cp "$here/M9GoldenRenderTest.java" "$here/M9GoldenLookCases.java" "$here/M9GoldenGpuTest.java" "$test_dir/"
# 5.26 and later: a lens matched to another one.
if [ -f "$tree/app/src/main/java/com/particlesdevs/photoncamera/lens/LensMatch526.java" ]; then
    mkdir -p "$test_dir/../lens"
    cp "$here/LensMatchGolden526.java" "$test_dir/../lens/"
fi

xml="$tree/app/build/test-results/testDebugUnitTest/TEST-com.particlesdevs.photoncamera.golden.$test.xml"
# Robolectric downloads its Android runtime from Maven Central the first time it runs. Later
# attempts fetch it from Google's mirror of Maven Central instead.
mirror=-Drobolectric.dependency.repo.url=https://maven-central.storage-download.googleapis.com/maven2
tool_options=${JAVA_TOOL_OPTIONS:-}
for attempt in 1 2 3; do
    rm -f "$xml"
    # Retry only when the check could not run: the build failed (e.g. Maven Central rate limits)
    # or Robolectric could not download its Android runtime. Otherwise the report's verdict stands.
    if (cd "$tree" && M9_GOLDEN_NATIVES="$natives" LD_LIBRARY_PATH="$natives${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
            M9_GOLDEN_EXPECTED="$here/expected.json" M9_GOLDEN_RECORD="$report/actual.json" \
            M9_GOLDEN_PREVIEW="$report/preview" JAVA_TOOL_OPTIONS="$tool_options" \
            bash gradlew --init-script "$here/test-heap.gradle" :app:testDebugUnitTest --tests "*$test" \
                --no-daemon --max-workers=2); then
        break
    fi
    if [ -f "$xml" ] && ! grep -q 'Failed to fetch maven artifact' "$xml"; then
        break
    fi
    if [ "$attempt" = 3 ]; then
        echo "golden render check could not be built, or Robolectric could not download its Android runtime"
        exit 1
    fi
    echo "golden render check did not run (attempt $attempt); retrying in 60 s with Google's Maven Central mirror"
    tool_options="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }$mirror"
    sleep 60
done
cp "$xml" "$report/"
python3 - "$xml" <<'PY'
import sys, xml.etree.ElementTree as ET
suite = ET.parse(sys.argv[1]).getroot()
out = suite.find('system-out')
for line in (out.text if out is not None and out.text else '').splitlines():
    if line.startswith('M9GOLDENRENDER'):
        print(line)
counts = {k: int(suite.attrib[k]) for k in ('tests', 'failures', 'errors', 'skipped')}
print('golden render check:', counts)
for case in suite.iter('testcase'):
    for kind in ('failure', 'error', 'skipped'):
        node = case.find(kind)
        if node is not None:
            print(kind + ':', node.get('message') or '')
if counts != {'tests': 1, 'failures': 0, 'errors': 0, 'skipped': 0}:
    sys.exit('golden render check failed or did not run')
PY
