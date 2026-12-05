"""Build 3.87 from 3.86: save 50 MP photographs from a sensor described at its binned size."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/fullres387'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_386.py', dest], check=True)
parent = dest / 'PhotonCamera_386'
candidate = dest / 'PhotonCamera_387'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.86-camera-report'], 'Unexpected 3.86 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.87-fullres-save', '3.86-camera-report')
assert fingerprint(inventory(candidate)) == pins['3.87-fullres-save'], 'Unexpected 3.87 candidate'
