"""5.02: no focus wait when the lens already stands still, and a faster M10-R noise step. On top of the verified 5.01 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.02-focus-and-noise'
PARENT = '5.01-dark-scene-exposure'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/focusnoise502'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_501.py', dest], check=True)
parent = dest / 'PhotonCamera_501'
candidate = dest / 'PhotonCamera_502'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.01 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.02 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27515'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.02 candidate', pins[VERSION])
