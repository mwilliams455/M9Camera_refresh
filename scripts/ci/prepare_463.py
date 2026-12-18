"""Rescue confirmed M10-R Auto profile cycles on the verified 4.62 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcycle463'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_462.py', dest], check=True)
parent = dest / 'PhotonCamera_462'
candidate = dest / 'PhotonCamera_463'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.62-m10r-option-c-probe'], 'Unexpected 4.62 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.63-m10r-cycle-rescue', '4.62-m10r-option-c-probe')
assert fingerprint(inventory(candidate)) == pins['4.63-m10r-cycle-rescue'], 'Unexpected 4.63 candidate'
