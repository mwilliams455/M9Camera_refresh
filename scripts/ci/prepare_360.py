"""Reconstruct the exact 3.59 source before applying the 3.60 meter clean-up patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/metercleanup360'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_359.py', dest], check=True)
parent = dest / 'PhotonCamera_359'
candidate = dest / 'PhotonCamera_360'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.59-autoisorule'], 'Unexpected 3.59 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'metercleanup360', '3.60-metercleanup', '3.59-autoisorule')
assert fingerprint(inventory(candidate)) == pins['3.60-metercleanup'], 'Unexpected 3.60 candidate'
