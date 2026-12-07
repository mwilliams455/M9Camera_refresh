"""Build 4.06 from 4.05 with queued M10-R JPEG saving."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rqueuedjpeg406'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_405.py', dest], check=True)
parent = dest / 'PhotonCamera_405'
candidate = dest / 'PhotonCamera_406'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.05-m10r-jpeg-overlap'], 'Unexpected 4.05 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.06-m10r-queued-jpeg', '4.05-m10r-jpeg-overlap')
assert fingerprint(inventory(candidate)) == pins['4.06-m10r-queued-jpeg'], 'Unexpected 4.06 candidate'
