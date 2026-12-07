"""Build 4.00 from 3.99 with M10-R benchmark resource timings."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rrenderdiagnostics400'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_399.py', dest], check=True)
parent = dest / 'PhotonCamera_399'
candidate = dest / 'PhotonCamera_400'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.99-m10r-save-benchmark'], 'Unexpected 3.99 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.00-m10r-render-diagnostics', '3.99-m10r-save-benchmark')
assert fingerprint(inventory(candidate)) == pins['4.00-m10r-render-diagnostics'], 'Unexpected 4.00 candidate'
