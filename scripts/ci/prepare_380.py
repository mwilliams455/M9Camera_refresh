"""Reconstruct M9Cam 3.80 with M10-R exposure readiness and spot white balance fixes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rspotwb380'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_379.py', dest], check=True)
parent = dest / 'PhotonCamera_379'
candidate = dest / 'PhotonCamera_380'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.79-m10r-dng-colour'], 'Unexpected 3.79 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.80-m10r-spot-wb', '3.79-m10r-dng-colour')
assert fingerprint(inventory(candidate)) == pins['3.80-m10r-spot-wb'], 'Unexpected 3.80 candidate'
