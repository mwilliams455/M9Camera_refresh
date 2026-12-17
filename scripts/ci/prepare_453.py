"""Verify M10-R warm white estimates independently of the matrix endpoints."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rwarm453'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_452.py', dest], check=True)
parent = dest / 'PhotonCamera_452'
candidate = dest / 'PhotonCamera_453'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.52-m10r-neutral-wb'], 'Unexpected 4.52 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.53-m10r-warm-auto', '4.52-m10r-neutral-wb')
assert fingerprint(inventory(candidate)) == pins['4.53-m10r-warm-auto'], 'Unexpected 4.53 candidate'

# Test-branch preflight: enumerate the verified parent digests to pin the daylight stage.
# Never include source contents, inputs outside the build scope, or any signing material.
import hashlib
files = inventory(candidate)
for name, digest in sorted(files.items()):
    print('M9_SCOPE_453', digest, name)
gradle = (candidate / 'app/build.gradle').read_bytes()
for old, new in [(b'versionCode 27466', b'versionCode 27467'),
                 (b'4.53-m10r-warm-auto', b'4.54-m10r-daylight'),
                 (b'M9Cam_4.53_M10RWarmAuto-', b'M9Cam_4.54_M10RDaylight-')]:
    assert gradle.count(old) == 1
    gradle = gradle.replace(old, new)
print('M9_GRADLE_454', hashlib.sha256(gradle).hexdigest())
