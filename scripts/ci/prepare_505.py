"""5.05: the green cast test switch of M9 Auto white may take out more in near darkness. On top of the verified 5.04 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.05-green-in-the-dark'
PARENT = '5.04-green-cast'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/greendark505'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_504.py', dest], check=True)
parent = dest / 'PhotonCamera_504'
candidate = dest / 'PhotonCamera_505'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.04 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.05 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27518'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.05 candidate', pins[VERSION])
