"""5.17: M10-R whites on a lens the app has no calibration for. On top of the verified 5.16 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.17-other-phones-white'
PARENT = '5.16-softer-grain'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lenswhite517'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_516.py', dest], check=True)
parent = dest / 'PhotonCamera_516'
candidate = dest / 'PhotonCamera_517'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.16 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.17 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27530'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.17 candidate', pins[VERSION])
