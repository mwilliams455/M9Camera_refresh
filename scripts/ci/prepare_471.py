"""4.71: plain M9 meter test switch; M9 colour live view loses the preview's black floor and over-read on large lifts. On top of the verified 4.70 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.71-m9-plain-meter'
PARENT = '4.70-m9-backlight-fix'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9meter471'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_470.py', dest], check=True)
parent = dest / 'PhotonCamera_470'
candidate = dest / 'PhotonCamera_471'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.70 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.71 candidate'
print('Verified 4.71 candidate', pins[VERSION])
