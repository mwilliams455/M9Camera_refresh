"""M9 Auto backlit-subject exposure test switch (off by default), on top of the verified 4.68 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.69-m9-backlight-test'
PARENT = '4.68-m9-yellow-test'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9backlight469'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_468.py', dest], check=True)
parent = dest / 'PhotonCamera_468'
candidate = dest / 'PhotonCamera_469'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.68 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.69 candidate'
print('Verified 4.69 candidate', pins[VERSION])
