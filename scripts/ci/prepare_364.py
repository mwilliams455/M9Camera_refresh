"""Reconstruct the exact 3.63 source before applying the 3.64 zoom-pill patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/wheelpill364'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_363.py', dest], check=True)
parent = dest / 'PhotonCamera_363'
candidate = dest / 'PhotonCamera_364'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.63-zoomwheel'], 'Unexpected 3.63 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'wheelpill364', '3.64-wheelpill', '3.63-zoomwheel')
assert fingerprint(inventory(candidate)) == pins['3.64-wheelpill'], 'Unexpected 3.64 candidate'
