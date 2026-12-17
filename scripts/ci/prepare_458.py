"""Apply the 4.58 M10-R Auto indoor mixed-light guard to the verified 4.57 build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rmixed458'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_457.py', dest], check=True)
parent = dest / 'PhotonCamera_457'
candidate = dest / 'PhotonCamera_458'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.57-m10r-zoom'], 'Unexpected 4.57 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.58-m10r-mixed-light', '4.57-m10r-zoom')
assert fingerprint(inventory(candidate)) == pins['4.58-m10r-mixed-light'], 'Unexpected 4.58 candidate'
