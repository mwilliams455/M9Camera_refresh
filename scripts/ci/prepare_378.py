"""Reconstruct M9Cam 3.78 with the M10-R JPEG look embedded in editable DNGs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdnglook378'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_377.py', dest], check=True)
parent = dest / 'PhotonCamera_377'
candidate = dest / 'PhotonCamera_378'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.77-m10r-tracking'], 'Unexpected 3.77 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.78-m10r-dng-look', '3.77-m10r-tracking')
assert fingerprint(inventory(candidate)) == pins['3.78-m10r-dng-look'], 'Unexpected 3.78 candidate'
