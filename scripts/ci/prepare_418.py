"""Build the optional M9 golden-browns test on the 4.17 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/goldenbrowns418'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_417.py', dest], check=True)
parent = dest / 'PhotonCamera_417'
candidate = dest / 'PhotonCamera_418'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.17-m10r-chart-colour'], 'Unexpected 4.17 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.18-m9-golden-browns', '4.17-m10r-chart-colour')
assert fingerprint(inventory(candidate)) == pins['4.18-m9-golden-browns'], 'Unexpected 4.18 candidate'
