"""Reconstruct M9Cam 3.79 with the denser M10-R DNG colour profile."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdngcolour379'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_378.py', dest], check=True)
parent = dest / 'PhotonCamera_378'
candidate = dest / 'PhotonCamera_379'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.78-m10r-dng-look'], 'Unexpected 3.78 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.79-m10r-dng-colour', '3.78-m10r-dng-look')
assert fingerprint(inventory(candidate)) == pins['3.79-m10r-dng-colour'], 'Unexpected 3.79 candidate'
