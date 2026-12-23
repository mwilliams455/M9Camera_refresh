"""4.87: a quick preview while a photo is processed, and JPEGs written on several cores. On top of the verified 4.86 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.87-quick-preview'
PARENT = '4.86-faster-fullres'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/quickpreview487'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_486.py', dest], check=True)
parent = dest / 'PhotonCamera_486'
candidate = dest / 'PhotonCamera_487'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.86 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.87 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27500'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.87 candidate', pins[VERSION])
