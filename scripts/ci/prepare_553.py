"""5.53: matched lenses in the light between their two matches. On top of the verified 5.52 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.53-between'
PARENT = '5.52-sliders'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/between553'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_552.py', dest], check=True)
parent = dest / 'PhotonCamera_552'
candidate = dest / 'PhotonCamera_553'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.52 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.53 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27566'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.53 candidate', pins[VERSION])
