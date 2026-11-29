"""Reconstruct the exact 3.65 source before applying the manual control rail fix."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/manualrail366'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_365.py', dest], check=True)
parent = dest / 'PhotonCamera_365'
candidate = dest / 'PhotonCamera_366'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.65-camerapicker'], 'Unexpected 3.65 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'manualrail366', '3.66-manualrail', '3.65-camerapicker')
assert fingerprint(inventory(candidate)) == pins['3.66-manualrail'], 'Unexpected 3.66 candidate'
