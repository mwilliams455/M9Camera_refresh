"""Restore the active camera controller on resume on top of 4.35."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/cameraresume436'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_435.py', dest], check=True)
parent = dest / 'PhotonCamera_435'
candidate = dest / 'PhotonCamera_436'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.35-mono-centre-meter'], 'Unexpected 4.35 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.36-camera-resume', '4.35-mono-centre-meter')
assert fingerprint(inventory(candidate)) == pins['4.36-camera-resume'], 'Unexpected 4.36 candidate'
