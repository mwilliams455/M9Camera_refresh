"""5.01: M10-R and Monochrom photos of dark scenes get the exposure the phone had only brightened in, and M10-R JPEGs say when they were taken. On top of the verified 5.00 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.01-dark-scene-exposure'
PARENT = '5.00-m9-less-waiting'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/darkexposure501'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_500.py', dest], check=True)
parent = dest / 'PhotonCamera_500'
candidate = dest / 'PhotonCamera_501'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.00 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.01 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27514'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.01 candidate', pins[VERSION])
