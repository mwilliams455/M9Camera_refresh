"""4.86: faster 50 MP M10-R and M9 photos (vector AMaZE for M10-R, lighter M9 noise and colour steps). On top of the verified 4.85 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.86-faster-fullres'
PARENT = '4.85-m10r-white-balance'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/fasterfullres486'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_485.py', dest], check=True)
parent = dest / 'PhotonCamera_485'
candidate = dest / 'PhotonCamera_486'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.85 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.86 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27499'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.86 candidate', pins[VERSION])
