"""Reconstruct the exact 3.68 source before applying the camera registry."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/camregistry370'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_368.py', dest], check=True)
parent = dest / 'PhotonCamera_368'
candidate = dest / 'PhotonCamera_370'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.68-zoommeta'], 'Unexpected 3.68 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'camregistry370', '3.70-camregistry', '3.68-zoommeta')
assert fingerprint(inventory(candidate)) == pins['3.70-camregistry'], 'Unexpected 3.70 candidate'
