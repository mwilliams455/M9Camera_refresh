"""Build 4.03 from 4.02 with the M10-R adaptive full-scene head search comparison."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rheadcadence403'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_402.py', dest], check=True)
parent = dest / 'PhotonCamera_402'
candidate = dest / 'PhotonCamera_403'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.02-m10r-detection-benchmark'], 'Unexpected 4.02 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.03-m10r-head-cadence', '4.02-m10r-detection-benchmark')
assert fingerprint(inventory(candidate)) == pins['4.03-m10r-head-cadence'], 'Unexpected 4.03 candidate'
