"""Reconstruct M9Cam 3.77 with shared subject tracking in the M10-R viewfinder."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rtracking377'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_376.py', dest], check=True)
parent = dest / 'PhotonCamera_376'
candidate = dest / 'PhotonCamera_377'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.76-m10r-raw-save'], 'Unexpected 3.76 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.77-m10r-tracking', '3.76-m10r-raw-save')
assert fingerprint(inventory(candidate)) == pins['3.77-m10r-tracking'], 'Unexpected 3.77 candidate'
