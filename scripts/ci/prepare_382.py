"""Reconstruct M9Cam 3.82: M9 and Monochrom take the 50 MP readout, with their RGB16 plane in native memory."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/largeraw382'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_381.py', dest], check=True)
parent = dest / 'PhotonCamera_381'
candidate = dest / 'PhotonCamera_382'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.81-large-raw'], 'Unexpected 3.81 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.82-large-raw', '3.81-large-raw')
assert fingerprint(inventory(candidate)) == pins['3.82-large-raw'], 'Unexpected 3.82 candidate'
