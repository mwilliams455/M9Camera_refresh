"""Reconstruct M9Cam 3.74 from the M10-R integration in 3.73."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rviewfinder374'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_373.py', dest], check=True)
parent = dest / 'PhotonCamera_373'
candidate = dest / 'PhotonCamera_374'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.73-m10r'], 'Unexpected 3.73 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.74-m10r-viewfinder', '3.73-m10r')
assert fingerprint(inventory(candidate)) == pins['3.74-m10r-viewfinder'], 'Unexpected 3.74 candidate'
