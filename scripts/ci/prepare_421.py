"""Build the optional M9 firmware Kelvin table test on the 4.20 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/kelvintable421'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_420.py', dest], check=True)
parent = dest / 'PhotonCamera_420'
candidate = dest / 'PhotonCamera_421'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.20-m9-lamp-white-fade'], 'Unexpected 4.20 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.21-m9-kelvin-table', '4.20-m9-lamp-white-fade')
assert fingerprint(inventory(candidate)) == pins['4.21-m9-kelvin-table'], 'Unexpected 4.21 candidate'
