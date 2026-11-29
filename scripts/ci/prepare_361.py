"""Reconstruct the exact 3.60 source before applying the 3.61 digital zoom patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/digitalzoom361'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_360.py', dest], check=True)
parent = dest / 'PhotonCamera_360'
candidate = dest / 'PhotonCamera_361'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.60-metercleanup'], 'Unexpected 3.60 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'digitalzoom361', '3.61-digitalzoom', '3.60-metercleanup')
assert fingerprint(inventory(candidate)) == pins['3.61-digitalzoom'], 'Unexpected 3.61 candidate'
