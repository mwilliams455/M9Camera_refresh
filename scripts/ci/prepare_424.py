"""Build the optional M9 auto white estimator test on the 4.23 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/autowhite424'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_423.py', dest], check=True)
parent = dest / 'PhotonCamera_423'
candidate = dest / 'PhotonCamera_424'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.23-m9-oranges'], 'Unexpected 4.23 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.24-m9-auto-white', '4.23-m9-oranges')
assert fingerprint(inventory(candidate)) == pins['4.24-m9-auto-white'], 'Unexpected 4.24 candidate'
