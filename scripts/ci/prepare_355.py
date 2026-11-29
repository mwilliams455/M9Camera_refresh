"""Reconstruct the exact 3.54 source before applying the 3.55 quick-hold patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/quickhold355'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_354.py', dest], check=True)
parent = dest / 'PhotonCamera_354'
candidate = dest / 'PhotonCamera_355'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.54-steadysettle'], 'Unexpected 3.54 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'quickhold355', '3.55-quickhold', '3.54-steadysettle')
assert fingerprint(inventory(candidate)) == pins['3.55-quickhold'], 'Unexpected 3.55 candidate'
