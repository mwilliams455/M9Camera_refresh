"""Build 4.02 from 4.01 with the M10-R live subject and eye detection comparison."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdetectionbenchmark402'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_401.py', dest], check=True)
parent = dest / 'PhotonCamera_401'
candidate = dest / 'PhotonCamera_402'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.01-m10r-preview-benchmark'], 'Unexpected 4.01 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.02-m10r-detection-benchmark', '4.01-m10r-preview-benchmark')
assert fingerprint(inventory(candidate)) == pins['4.02-m10r-detection-benchmark'], 'Unexpected 4.02 candidate'
