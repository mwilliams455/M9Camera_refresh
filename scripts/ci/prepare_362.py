"""Reconstruct the exact 3.61 source before applying the 3.62 press-and-hold zoom patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/zoomhold362'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_361.py', dest], check=True)
parent = dest / 'PhotonCamera_361'
candidate = dest / 'PhotonCamera_362'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.61-digitalzoom'], 'Unexpected 3.61 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'zoomhold362', '3.62-zoomhold', '3.61-digitalzoom')
assert fingerprint(inventory(candidate)) == pins['3.62-zoomhold'], 'Unexpected 3.62 candidate'
