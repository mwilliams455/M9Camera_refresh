"""5.03: Monochrom on the M9's meter (test switch), fresh light readings for M10-R, and a viewfinder that pauses at the press. On top of the verified 5.02 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.03-meter-and-shutter'
PARENT = '5.02-focus-and-noise'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/meterandshutter503'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_502.py', dest], check=True)
parent = dest / 'PhotonCamera_502'
candidate = dest / 'PhotonCamera_503'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.02 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.03 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27516'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.03 candidate', pins[VERSION])
