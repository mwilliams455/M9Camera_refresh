"""5.20: the M10-R skin look is off by default. On top of the verified 5.19 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.20-skin-default'
PARENT = '5.19-lens-colour'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/skindefault520'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_519.py', dest], check=True)
parent = dest / 'PhotonCamera_519'
candidate = dest / 'PhotonCamera_520'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.19 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.20 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27533'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.20 candidate', pins[VERSION])
