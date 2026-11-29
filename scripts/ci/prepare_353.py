"""Reconstruct the exact 3.52 source before applying the 3.53 metering-memory patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/metermemory353'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_352.py', dest], check=True)
parent = dest / 'PhotonCamera_352'
candidate = dest / 'PhotonCamera_353'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.52-settlemeter'], 'Unexpected 3.52 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'metermemory353', '3.53-metermemory', '3.52-settlemeter')
assert fingerprint(inventory(candidate)) == pins['3.53-metermemory'], 'Unexpected 3.53 candidate'
