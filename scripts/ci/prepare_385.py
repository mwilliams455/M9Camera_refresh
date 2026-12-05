"""Build 3.85 from 3.84: wait for a camera Android does not offer, and say why startup failed."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/camerareturn385'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_384.py', dest], check=True)
parent = dest / 'PhotonCamera_384'
candidate = dest / 'PhotonCamera_385'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.84-camera-startup'], 'Unexpected 3.84 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.85-camera-return', '3.84-camera-startup')
assert fingerprint(inventory(candidate)) == pins['3.85-camera-return'], 'Unexpected 3.85 candidate'
