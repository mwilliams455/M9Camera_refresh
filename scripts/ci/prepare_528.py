"""5.28: M10-R mode gets a light meter of its own (test switch, off by default). On top of the verified 5.27 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.28-m10r-meter'
PARENT = '5.27-lens-even'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rmeter528'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_527.py', dest], check=True)
parent = dest / 'PhotonCamera_527'
candidate = dest / 'PhotonCamera_528'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.27 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.28 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27541'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.28 candidate', pins[VERSION])
