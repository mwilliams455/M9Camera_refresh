"""5.36: M9 photos get what the meter asks for, and a telephoto the finished white of the main camera. On top of the verified 5.35 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.36-meter-answer'
PARENT = '5.35-keeps-light'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/meteranswer536'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_535.py', dest], check=True)
parent = dest / 'PhotonCamera_535'
candidate = dest / 'PhotonCamera_536'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.35 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.36 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27549'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.36 candidate', pins[VERSION])
