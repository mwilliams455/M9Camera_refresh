#!/usr/bin/env bash
# Golden render check: render the golden scenes through the M9 colour and Monochrom production
# cores of a reconstructed source tree and compare every output pixel with expected.json.
#   run.sh SOURCE_TREE OPENCV_JAVA_SO REPORT_DIR
# REPORT_DIR receives the test report, the hashes this run produced (actual.json) and small
# previews (PPM). Fails if the check did not run, if any render differs from the pinned value,
# or if a render is not repeatable or does not react to a one-bit RAW change.
set -euo pipefail
tree=$(realpath "$1"); opencv=$(realpath "$2"); report=$3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$report/preview"
report=$(realpath "$report")
natives=$(mktemp -d)
bash "$here/build_natives.sh" "$tree" "$opencv" "$natives"

test_dir="$tree/app/src/test/java/com/particlesdevs/photoncamera/golden"
mkdir -p "$test_dir"
cp "$here/M9GoldenRenderTest.java" "$test_dir/"

xml="$tree/app/build/test-results/testDebugUnitTest/TEST-com.particlesdevs.photoncamera.golden.M9GoldenRenderTest.xml"
for attempt in 1 2 3; do
    rm -f "$xml"
    # Retry only when the build itself failed (e.g. Maven Central rate limits): a report means
    # the check ran, and its verdict stands.
    if (cd "$tree" && M9_GOLDEN_NATIVES="$natives" LD_LIBRARY_PATH="$natives${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
            M9_GOLDEN_EXPECTED="$here/expected.json" M9_GOLDEN_RECORD="$report/actual.json" \
            M9_GOLDEN_PREVIEW="$report/preview" \
            bash gradlew :app:testDebugUnitTest --tests '*M9GoldenRenderTest' --no-daemon --max-workers=2); then
        break
    fi
    [ -f "$xml" ] && break
    [ "$attempt" = 3 ] && { echo "golden render check could not be built"; exit 1; }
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
