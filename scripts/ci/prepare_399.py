"""Build 3.99 from 3.98 with the on-device M10-R save benchmark."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rsavebenchmark399'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_398.py', dest], check=True)
parent = dest / 'PhotonCamera_398'
candidate = dest / 'PhotonCamera_399'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.98-m10r-dng-handoff'], 'Unexpected 3.98 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.99-m10r-save-benchmark', '3.98-m10r-dng-handoff')
assert fingerprint(inventory(candidate)) == pins['3.99-m10r-save-benchmark'], 'Unexpected 3.99 candidate'
