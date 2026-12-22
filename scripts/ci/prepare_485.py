"""4.85: the M10-R white fix becomes the Auto white, and the M10-R render uses up to 8 threads. On top of the verified 4.84 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.85-m10r-white-balance'
PARENT = '4.84-m10r-fullres-meter'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rwhitebalance485'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_484.py', dest], check=True)
parent = dest / 'PhotonCamera_484'
candidate = dest / 'PhotonCamera_485'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.84 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.85 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27498'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.85 candidate', pins[VERSION])
