"""5.38: the tint that a scene puts into the phone's lens shading map is taken out again. On top of the verified 5.37 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.38-even-colour'
PARENT = '5.37-same-light'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/evencolour538'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_537.py', dest], check=True)
parent = dest / 'PhotonCamera_537'
candidate = dest / 'PhotonCamera_538'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.37 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.38 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27551'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.38 candidate', pins[VERSION])
