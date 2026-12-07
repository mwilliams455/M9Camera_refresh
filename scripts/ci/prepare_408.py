"""Build 4.08 from 4.07 with exact M10-R colour lookups and shutter timing."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcolour408'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_407.py', dest], check=True)
parent = dest / 'PhotonCamera_407'
candidate = dest / 'PhotonCamera_408'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.07-m10r-detail-buffers'], 'Unexpected 4.07 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.08-m10r-colour-timing', '4.07-m10r-detail-buffers')
assert fingerprint(inventory(candidate)) == pins['4.08-m10r-colour-timing'], 'Unexpected 4.08 candidate'
