"""4.99: M10-R and M9 RAWs are written straight from the camera's samples, the M10-R look is sampled beside that, and M10-R JPEGs are written once. On top of the verified 4.98 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.99-m10r-raw-save'
PARENT = '4.98-monochrom-jpeg'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/rawsave499'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_498.py', dest], check=True)
parent = dest / 'PhotonCamera_498'
candidate = dest / 'PhotonCamera_499'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.98 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.99 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27512'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.99 candidate', pins[VERSION])
