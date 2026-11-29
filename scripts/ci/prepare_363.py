"""Reconstruct the exact 3.62 source before applying the 3.63 zoom wheel patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/zoomwheel363'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_362.py', dest], check=True)
parent = dest / 'PhotonCamera_362'
candidate = dest / 'PhotonCamera_363'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.62-zoomhold'], 'Unexpected 3.62 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'zoomwheel363', '3.63-zoomwheel', '3.62-zoomhold')
assert fingerprint(inventory(candidate)) == pins['3.63-zoomwheel'], 'Unexpected 3.63 candidate'
