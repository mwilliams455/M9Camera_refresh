"""M9 yellow fix as a same-RAW comparison JPEG (off by default), on top of the verified 4.67 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.68-m9-yellow-test'
PARENT = '4.67-m9-lamp-test'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9yellow468'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_467.py', dest], check=True)
parent = dest / 'PhotonCamera_467'
candidate = dest / 'PhotonCamera_468'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.67 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.68 candidate'
print('Verified 4.68 candidate', pins[VERSION])
