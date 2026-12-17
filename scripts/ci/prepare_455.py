"""Build the M10-R shade and dim Auto preview and capture test stage."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rshade455'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_454.py', dest], check=True)
parent = dest / 'PhotonCamera_454'
candidate = dest / 'PhotonCamera_455'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.54-m10r-daylight'], 'Unexpected 4.54 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.55-m10r-shade', '4.54-m10r-daylight')
assert fingerprint(inventory(candidate)) == pins['4.55-m10r-shade'], 'Unexpected 4.55 candidate'
