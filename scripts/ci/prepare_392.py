"""Build 3.92 from 3.91: the M10-R live view keeps its look at 50 MP."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rlook392'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_391.py', dest], check=True)
parent = dest / 'PhotonCamera_391'
candidate = dest / 'PhotonCamera_392'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.91-iso-tag'], 'Unexpected 3.91 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.92-m10r-late-look', '3.91-iso-tag')
assert fingerprint(inventory(candidate)) == pins['3.92-m10r-late-look'], 'Unexpected 3.92 candidate'
