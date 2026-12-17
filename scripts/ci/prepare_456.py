"""Build the M10-R daylight and shade Auto preview and capture test stage."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdaylight456'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_455.py', dest], check=True)
parent = dest / 'PhotonCamera_455'
candidate = dest / 'PhotonCamera_456'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.55-m10r-shade'], 'Unexpected 4.55 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.56-m10r-daylight-guard', '4.55-m10r-shade')
assert fingerprint(inventory(candidate)) == pins['4.56-m10r-daylight-guard'], 'Unexpected 4.56 candidate'
