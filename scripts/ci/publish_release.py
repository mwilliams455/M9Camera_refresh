#!/usr/bin/env python3
"""Publish a CI-built M9Cam installer as a GitHub Release.

  publish_release.py INSTALLER_DIR COMMIT_SHA RUN_ID [--dry-run]

INSTALLER_DIR is an M9Cam-*-installer artifact: one signed APK, SHA256SUMS.txt and the
verification reports, with PACKAGED_VERIFICATION.json from patches/exactperf1a/package.py.
The release is tagged m9cam-<version> (e.g. m9cam-3.68-zoommeta, m9cam-3.93-render-perf)
at COMMIT_SHA. A version that already has a release is left as it is. The release is marked
latest only when no released version is newer. Uses the gh CLI with GH_TOKEN (contents: write).
"""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

ASSETS = ('SHA256SUMS.txt', 'PACKAGED_VERIFICATION.json', 'SOURCE_VERIFICATION.json',
          'TEST_VERIFICATION.json', 'NATIVE_PROVENANCE.json', 'MODEL_PROVENANCE.json')


# A version name: major.minor (two digits), then a lower-case name of one or more
# hyphen-separated words, e.g. 3.72-shootingcontrols or 3.93-render-perf.
VERSION = r'(\d+)\.(\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*'


def version_number(version):
    m = re.fullmatch(VERSION, version)
    if not m:
        raise SystemExit(f'unexpected version name: {version}')
    return int(m.group(1)) * 100 + int(m.group(2))


def installer(directory):
    report = json.loads((directory / 'PACKAGED_VERIFICATION.json').read_text())
    if report.get('status') != 'PASS':
        raise SystemExit('packaging report has not passed')
    apks = sorted(directory.glob('*.apk'))
    if len(apks) != 1:
        raise SystemExit(f'expected one APK in {directory}: {[p.name for p in apks]}')
    apk = apks[0]
    digest = hashlib.sha256(apk.read_bytes()).hexdigest()
    if digest != report['sha256']:
        raise SystemExit(f'{apk.name} SHA-256 {digest} differs from the packaging report {report["sha256"]}')
    sums = (directory / 'SHA256SUMS.txt').read_text().split()
    if sums[:2] != [digest, apk.name]:
        raise SystemExit('SHA256SUMS.txt does not match the APK')
    version_number(report['version'])
    return apk, report


def released_versions(run):
    tags = run(['gh', 'release', 'list', '--limit', '1000', '--json', 'tagName', '--jq', '.[].tagName'])
    return {t[len('m9cam-'):] for t in tags.split() if t.startswith('m9cam-')}


def notes(report, apk, commit, run_id, directory):
    repo = os.environ.get('GITHUB_REPOSITORY', '')
    server = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')
    lines = [
        f'Signed test installer for M9Cam {report["version"]} (version code {report["versionCode"]}).',
        '',
        f'- File: `{apk.name}` ({report["bytes"]:,} bytes)',
        f'- SHA-256: `{report["sha256"]}`',
        f'- Commit: {commit}',
        f'- Build: {server}/{repo}/actions/runs/{run_id}' if repo else f'- Build run: {run_id}',
        f'- Parent version: {report.get("parent", "unknown")}',
    ]
    tests = directory / 'TEST_VERIFICATION.json'
    if tests.is_file():
        t = json.loads(tests.read_text())
        suites = t.get('suites', {})
        if suites:
            lines.append(f'- Unit tests: {sum(suites.values())} tests in {len(suites)} suites, '
                         f'{t.get("failures", 0)} failures')
    if report.get('phoneTimingAndVisualValidationPending'):
        lines += ['', 'Built and verified in CI; behaviour on the phone is checked separately.']
    lines += ['', 'The patch stage under `patches/` at this commit describes the changes.']
    return '\n'.join(lines) + '\n'


def main(argv):
    dry = '--dry-run' in argv
    args = [a for a in argv if a != '--dry-run']
    if len(args) != 3:
        raise SystemExit(__doc__)
    directory, commit, run_id = Path(args[0]), args[1], args[2]
    if not re.fullmatch(r'[0-9a-f]{40}', commit) or not run_id.isdigit():
        raise SystemExit('expected a full commit SHA and a numeric run ID')

    def run(cmd):
        return subprocess.run(cmd, check=True, text=True, capture_output=True).stdout

    apk, report = installer(directory)
    version = report['version']
    tag = 'm9cam-' + version
    existing = set() if dry else released_versions(run)
    if version in existing:
        print(f'{tag} is already released; leaving it unchanged')
        return
    newer = [v for v in existing if re.fullmatch(VERSION, v)
             and version_number(v) > version_number(version)]
    title = 'M9Cam ' + apk.stem.removeprefix('M9Cam_').replace('_', ' ')
    body = directory / 'RELEASE_NOTES.md'
    body.write_text(notes(report, apk, commit, run_id, directory))
    assets = [str(apk)] + [str(directory / a) for a in ASSETS if (directory / a).is_file()]
    cmd = ['gh', 'release', 'create', tag, '--target', commit, '--title', title,
           '--notes-file', str(body), '--latest=' + ('false' if newer else 'true'), *assets]
    if dry:
        print(' '.join(cmd))
        print(body.read_text())
        return
    run(cmd)
    print(f'Published {tag} at {commit} with {len(assets)} files')


if __name__ == '__main__':
    main(sys.argv[1:])
