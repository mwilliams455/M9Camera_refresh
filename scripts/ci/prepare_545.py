"""5.45: a switch that makes a photo's corners as bright as its middle. On top of the verified 5.44 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.45-even-corners'
PARENT = '5.44-kept-exposure'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/evencorners545'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_544.py', dest], check=True)
parent = dest / 'PhotonCamera_544'
candidate = dest / 'PhotonCamera_545'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.44 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.45 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27558'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.45 candidate', pins[VERSION])
