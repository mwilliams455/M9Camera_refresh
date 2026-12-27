"""5.12: one brightness limit in near darkness, at 12 MP and 50 MP. On top of the verified 5.11 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.12-near-dark-limit'
PARENT = '5.11-mono-colour-filters'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/neardark512'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_511.py', dest], check=True)
parent = dest / 'PhotonCamera_511'
candidate = dest / 'PhotonCamera_512'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 5.11 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.12 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27525'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.12 candidate', pins[VERSION])
