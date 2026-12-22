"""4.81: M10-R white balance fix, saved as a second JPEG for comparison. On top of the verified 4.80 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.81-m10r-white-fix'
PARENT = '4.80-m10r-white-test'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rwhitefix481'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_480.py', dest], check=True)
parent = dest / 'PhotonCamera_480'
candidate = dest / 'PhotonCamera_481'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.80 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.81 candidate'
print('Verified 4.81 candidate', pins[VERSION])
