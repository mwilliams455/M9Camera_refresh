"""4.94: less time between pressing the shutter and the exposure, in every mode. On top of the verified 4.93 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.94-quicker-shutter'
PARENT = '4.93-raw-look-fix'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/shutter494'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_493.py', dest], check=True)
parent = dest / 'PhotonCamera_493'
candidate = dest / 'PhotonCamera_494'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.93 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.94 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27507'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.94 candidate', pins[VERSION])
