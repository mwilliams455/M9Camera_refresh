"""4.70: backlight rule engages when the phone exposed for the background; scene-dependent meter over-read. On top of the verified 4.69 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.70-m9-backlight-fix'
PARENT = '4.69-m9-backlight-test'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9backlight470'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_469.py', dest], check=True)
parent = dest / 'PhotonCamera_469'
candidate = dest / 'PhotonCamera_470'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.69 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.70 candidate'
print('Verified 4.70 candidate', pins[VERSION])
