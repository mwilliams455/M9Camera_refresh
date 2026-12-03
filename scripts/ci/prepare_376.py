"""Reconstruct M9Cam 3.76 with the M10-R RAW save fix."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/rawsave376'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_375.py', dest], check=True)
parent = dest / 'PhotonCamera_375'
candidate = dest / 'PhotonCamera_376'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.75-camera-names'], 'Unexpected 3.75 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.76-m10r-raw-save', '3.75-camera-names')
assert fingerprint(inventory(candidate)) == pins['3.76-m10r-raw-save'], 'Unexpected 3.76 candidate'
