"""4.89: faster M9 colour, demosaic side steps and RAW scaling, with the same pixels. On top of the verified 4.88 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.89-faster-m9-colour'
PARENT = '4.88-switch-while-saving'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9colourruns489'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_488.py', dest], check=True)
parent = dest / 'PhotonCamera_488'
candidate = dest / 'PhotonCamera_489'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.88 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.89 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27502'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.89 candidate', pins[VERSION])
