"""Reconstruct the exact 3.58 source before applying the 3.59 M9 Auto ISO rule patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/autoisorule359'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_358.py', dest], check=True)
parent = dest / 'PhotonCamera_358'
candidate = dest / 'PhotonCamera_359'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.58-monotiming'], 'Unexpected 3.58 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'autoisorule359', '3.59-autoisorule', '3.58-monotiming')
assert fingerprint(inventory(candidate)) == pins['3.59-autoisorule'], 'Unexpected 3.59 candidate'
