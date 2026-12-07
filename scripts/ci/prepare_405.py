"""Build 4.05 from 4.04 with the optional M10-R JPEG overlap comparison."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rjpegoverlap405'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_404.py', dest], check=True)
parent = dest / 'PhotonCamera_404'
candidate = dest / 'PhotonCamera_405'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.04-m10r-cadence-reasons'], 'Unexpected 4.04 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.05-m10r-jpeg-overlap', '4.04-m10r-cadence-reasons')
assert fingerprint(inventory(candidate)) == pins['4.05-m10r-jpeg-overlap'], 'Unexpected 4.05 candidate'
