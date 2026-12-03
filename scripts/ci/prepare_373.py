"""Reconstruct 3.72 and add the M10-R camera."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcamera373'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_372.py', dest], check=True)
parent = dest / 'PhotonCamera_372'
candidate = dest / 'PhotonCamera_373'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.72-shootingcontrols'], 'Unexpected 3.72 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.73-m10r', '3.72-shootingcontrols')
assert fingerprint(inventory(candidate)) == pins['3.73-m10r'], 'Unexpected 3.73 candidate'
