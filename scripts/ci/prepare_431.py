"""Build the M10-R look without chart colour (never applied, no switch) on the 4.30 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rchartoff431'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_430.py', dest], check=True)
parent = dest / 'PhotonCamera_430'
candidate = dest / 'PhotonCamera_431'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.30-m10r-look-fixed'], 'Unexpected 4.30 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.31-m10r-chart-off', '4.30-m10r-look-fixed')
assert fingerprint(inventory(candidate)) == pins['4.31-m10r-chart-off'], 'Unexpected 4.31 candidate'
