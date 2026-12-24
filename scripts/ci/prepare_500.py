"""5.00: M9 JPEGs are written once, with their details, and the first photo no longer waits for the meter's check. On top of the verified 4.99 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '5.00-m9-less-waiting'
PARENT = '4.99-m10r-raw-save'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9lesswaiting500'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_499.py', dest], check=True)
parent = dest / 'PhotonCamera_499'
candidate = dest / 'PhotonCamera_500'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.99 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 5.00 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27513'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 5.00 candidate', pins[VERSION])
