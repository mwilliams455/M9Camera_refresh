"""Correct the M10-R shading grid and DNG bounds for a digital RAW crop."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rshading437'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_436.py', dest], check=True)
parent = dest / 'PhotonCamera_436'
candidate = dest / 'PhotonCamera_437'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.36-camera-resume'], 'Unexpected 4.36 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.37-m10r-shading', '4.36-camera-resume')
assert fingerprint(inventory(candidate)) == pins['4.37-m10r-shading'], 'Unexpected 4.37 candidate'
