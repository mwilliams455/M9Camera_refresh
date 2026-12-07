"""Build 4.01 from 4.00 with the M10-R live-preview comparison."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rpreviewbenchmark401'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_400.py', dest], check=True)
parent = dest / 'PhotonCamera_400'
candidate = dest / 'PhotonCamera_401'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.00-m10r-render-diagnostics'], 'Unexpected 4.00 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.01-m10r-preview-benchmark', '4.00-m10r-render-diagnostics')
assert fingerprint(inventory(candidate)) == pins['4.01-m10r-preview-benchmark'], 'Unexpected 4.01 candidate'
