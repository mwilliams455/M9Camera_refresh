"""4.96: M10-R photos are reconstructed, coloured and written in one pass. On top of the verified 4.95 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.96-m10r-one-pass'
PARENT = '4.95-quicker-raw-save'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/onepass496'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_495.py', dest], check=True)
parent = dest / 'PhotonCamera_495'
candidate = dest / 'PhotonCamera_496'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.95 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.96 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27509'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.96 candidate', pins[VERSION])
