"""5.09: M9's edge and second noise step beside the demosaic, and a lighter GPU program. On top of the verified 5.08 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.09-m9-side-by-side'
PARENT = '5.08-dark-viewfinder'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9beside509'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_508.py', dest], check=True)
parent = dest / 'PhotonCamera_508'
candidate = dest / 'PhotonCamera_509'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.08 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.09 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27522'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.09 candidate', pins[VERSION])
