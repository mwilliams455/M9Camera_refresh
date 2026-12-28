"""5.26: any lens can be matched to another one with two photos of the same thing. On top of the verified 5.25 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.26-match-a-lens'
PARENT = '5.25-any-lens-colour'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lensmatch526'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_525.py', dest], check=True)
parent = dest / 'PhotonCamera_525'
candidate = dest / 'PhotonCamera_526'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.25 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.26 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27539'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.26 candidate', pins[VERSION])
