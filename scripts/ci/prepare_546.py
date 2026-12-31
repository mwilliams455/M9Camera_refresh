"""5.46: the white balance settles sooner after a lens change. On top of the verified 5.45 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.46-sooner-white'
PARENT = '5.45-even-corners'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/soonerwhite546'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_545.py', dest], check=True)
parent = dest / 'PhotonCamera_545'
candidate = dest / 'PhotonCamera_546'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.45 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.46 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27559'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.46 candidate', pins[VERSION])
