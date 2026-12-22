"""4.83: an optional M10-R exposure for backlit subjects, and a record of the M10-R exposure. On top of the verified 4.82 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.83-m10r-backlight'
PARENT = '4.82-m10r-white-daylight'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rbacklight483'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_482.py', dest], check=True)
parent = dest / 'PhotonCamera_482'
candidate = dest / 'PhotonCamera_483'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.82 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.83 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27496'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.83 candidate', pins[VERSION])
