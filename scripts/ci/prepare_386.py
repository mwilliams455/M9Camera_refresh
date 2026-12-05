"""Build 3.86 from 3.85: save a report when the camera does not start."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/camerareport386'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_385.py', dest], check=True)
parent = dest / 'PhotonCamera_385'
candidate = dest / 'PhotonCamera_386'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.85-camera-return'], 'Unexpected 3.85 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.86-camera-report', '3.85-camera-return')
assert fingerprint(inventory(candidate)) == pins['3.86-camera-report'], 'Unexpected 3.86 candidate'
