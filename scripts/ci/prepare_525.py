"""5.25: one lens colour correction for all three modes, for every phone of a measured model, and an estimate for other lenses. On top of the verified 5.24 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.25-any-lens-colour'
PARENT = '5.24-m9-no-guard'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lenscolour525'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_524.py', dest], check=True)
parent = dest / 'PhotonCamera_524'
candidate = dest / 'PhotonCamera_525'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.24 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.25 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27538'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.25 candidate', pins[VERSION])
