"""Reconstruct the exact 3.64 source before applying the camera picker."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/camerapicker365'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_364.py', dest], check=True)
parent = dest / 'PhotonCamera_364'
candidate = dest / 'PhotonCamera_365'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.64-wheelpill'], 'Unexpected 3.64 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'camerapicker365', '3.65-camerapicker', '3.64-wheelpill')
assert fingerprint(inventory(candidate)) == pins['3.65-camerapicker'], 'Unexpected 3.65 candidate'
