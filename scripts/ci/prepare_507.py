"""5.07: M9's green cast switch needs fewer greys in near darkness. On top of the verified 5.06 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.07-green-in-noise'
PARENT = '5.06-m10r-skin'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/greengreys507'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_506.py', dest], check=True)
parent = dest / 'PhotonCamera_506'
candidate = dest / 'PhotonCamera_507'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.06 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.07 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27520'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.07 candidate', pins[VERSION])
