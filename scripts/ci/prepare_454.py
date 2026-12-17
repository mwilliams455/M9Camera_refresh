"""Build the M10-R daylight Auto preview and capture test stage."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdaylight454'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_453.py', dest], check=True)
parent = dest / 'PhotonCamera_453'
candidate = dest / 'PhotonCamera_454'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.53-m10r-warm-auto'], 'Unexpected 4.53 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.54-m10r-daylight', '4.53-m10r-warm-auto')
assert fingerprint(inventory(candidate)) == pins['4.54-m10r-daylight'], 'Unexpected 4.54 candidate'
