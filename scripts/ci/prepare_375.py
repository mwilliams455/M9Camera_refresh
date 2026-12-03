"""Reconstruct M9Cam 3.75 with per-camera photo filenames."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/cameranames375'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_374.py', dest], check=True)
parent = dest / 'PhotonCamera_374'
candidate = dest / 'PhotonCamera_375'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.74-m10r-viewfinder'], 'Unexpected 3.74 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.75-camera-names', '3.74-m10r-viewfinder')
assert fingerprint(inventory(candidate)) == pins['3.75-camera-names'], 'Unexpected 3.75 candidate'
