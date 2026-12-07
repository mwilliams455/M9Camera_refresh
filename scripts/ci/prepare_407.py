"""Build 4.07 from 4.06 with bounded M10-R detail buffers."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdetailbuffers407'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_406.py', dest], check=True)
parent = dest / 'PhotonCamera_406'
candidate = dest / 'PhotonCamera_407'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.06-m10r-queued-jpeg'], 'Unexpected 4.06 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.07-m10r-detail-buffers', '4.06-m10r-queued-jpeg')
assert fingerprint(inventory(candidate)) == pins['4.07-m10r-detail-buffers'], 'Unexpected 4.07 candidate'
