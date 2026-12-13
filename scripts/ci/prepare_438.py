"""Add precise zoom steps, cumulative pinch and a single preview zoom on 4.37."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/zoomsteps438'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_437.py', dest], check=True)
parent = dest / 'PhotonCamera_437'
candidate = dest / 'PhotonCamera_438'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.37-m10r-shading'], 'Unexpected 4.37 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.38-zoom-steps', '4.37-m10r-shading')
assert fingerprint(inventory(candidate)) == pins['4.38-zoom-steps'], 'Unexpected 4.38 candidate'
