"""Build the M9 golden browns at half strength (7 degrees) on the 4.28 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/goldenhalf429'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_428.py', dest], check=True)
parent = dest / 'PhotonCamera_428'
candidate = dest / 'PhotonCamera_429'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.28-m9-look-fixed'], 'Unexpected 4.28 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.29-m9-golden-half', '4.28-m9-look-fixed')
assert fingerprint(inventory(candidate)) == pins['4.29-m9-golden-half'], 'Unexpected 4.29 candidate'
