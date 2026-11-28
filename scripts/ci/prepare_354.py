"""Reconstruct the exact 3.53 source before applying the 3.54 steady-settle patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/steadysettle354'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_353.py', dest], check=True)
parent = dest / 'PhotonCamera_353'
candidate = dest / 'PhotonCamera_354'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.53-metermemory'], 'Unexpected 3.53 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'steadysettle354', '3.54-steadysettle', '3.53-metermemory')
assert fingerprint(inventory(candidate)) == pins['3.54-steadysettle'], 'Unexpected 3.54 candidate'
