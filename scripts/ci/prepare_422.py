"""Build the optional learned phone tint correction test on the 4.21 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/phonetint422'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_421.py', dest], check=True)
parent = dest / 'PhotonCamera_421'
candidate = dest / 'PhotonCamera_422'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.21-m9-kelvin-table'], 'Unexpected 4.21 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.22-m9-phone-tint', '4.21-m9-kelvin-table')
assert fingerprint(inventory(candidate)) == pins['4.22-m9-phone-tint'], 'Unexpected 4.22 candidate'
