"""Apply the PhotonCamera eefa99a gallery comparison update to 4.41."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/compare442'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_441.py', dest], check=True)
parent = dest / 'PhotonCamera_441'
candidate = dest / 'PhotonCamera_442'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.41-viewfinder-blur'], 'Unexpected 4.41 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.42-gallery-compare', '4.41-viewfinder-blur')
assert fingerprint(inventory(candidate)) == pins['4.42-gallery-compare'], 'Unexpected 4.42 candidate'
