#!/usr/bin/env python3
"""Find the newest M9Cam version on this branch, for the current-build workflow.

Every version adds scripts/ci/prepare_NNN.py, which reconstructs PhotonCamera_NNN. The workflow
builds whichever is newest, so it follows main without per-version edits.

  current_build.py detect               KEY=VALUE lines for $GITHUB_ENV:
                                        M9_CURRENT=367, M9_VERSION=3.67
  current_build.py outputs REPORTS APK_DIR
                                        M9_STAGE_REPORT (the stage's verification report) and
                                        M9_APK (the Gradle APK) for that version
"""
from pathlib import Path
import json
import re
import sys

CI = Path(__file__).resolve().parent
# The oldest version the current-build pipeline (natives rebuilt and compared with 3.64,
# packaged from the 3.13 baseline) is proven for.
OLDEST = 364


def newest():
    numbers = [int(m.group(1)) for p in CI.glob('prepare_*.py')
               if (m := re.fullmatch(r'prepare_(\d{3})\.py', p.name))]
    if not numbers or max(numbers) < OLDEST:
        raise SystemExit(f'no prepare script at or after {OLDEST}: {sorted(numbers)}')
    return max(numbers)


def dotted(number):
    return f'{number // 100}.{number % 100:02d}'


def detect():
    number = newest()
    print(f'M9_CURRENT={number}')
    print(f'M9_VERSION={dotted(number)}')


def stage_version(path):
    # The folder also holds other reports, such as MODEL_PROVENANCE.json (a list).
    report = json.loads(path.read_text())
    return str(report.get('version', '')) if isinstance(report, dict) else ''


def outputs(reports, apk_dir):
    version = dotted(newest())
    # The workflow uses a numeric series for native and emulator checks.
    # Select the matching patch release for the signed APK and verification report.
    if version == '4.46' and (CI.parents[1] / 'patches/quiet446a/source-hashes.json').is_file():
        version = '4.46A'
    stage = [p for p in sorted(Path(reports).glob('*.json')) if stage_version(p).startswith(version + '-')]
    if len(stage) != 1:
        raise SystemExit(f'expected one {version} stage report in {reports}: {[p.name for p in stage]}')
    apks = sorted(Path(apk_dir).glob(f'M9Cam_{version}_*-debug.apk'))
    if len(apks) != 1:
        raise SystemExit(f'expected one M9Cam_{version}_*-debug.apk in {apk_dir}: {[p.name for p in apks]}')
    print(f'M9_STAGE_REPORT={stage[0].resolve()}')
    print(f'M9_APK={apks[0].resolve()}')


if __name__ == '__main__':
    if sys.argv[1:2] == ['detect'] and len(sys.argv) == 2:
        detect()
    elif sys.argv[1:2] == ['outputs'] and len(sys.argv) == 4:
        outputs(*sys.argv[2:4])
    else:
        raise SystemExit(__doc__)
