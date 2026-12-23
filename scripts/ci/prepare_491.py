"""4.91: faster Monochrom photos with the same pixels. On top of the verified 4.90 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.91-faster-monochrom'
PARENT = '4.90-faster-m10r'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monoruns491'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_490.py', dest], check=True)
parent = dest / 'PhotonCamera_490'
candidate = dest / 'PhotonCamera_491'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.90 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.91 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27504'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.91 candidate', pins[VERSION])
