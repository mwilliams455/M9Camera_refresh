"""Build 3.95 from 3.94 with exact M9 phase-noise and chroma preparation kernels."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/renderperf395'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_394.py', dest], check=True)
parent = dest / 'PhotonCamera_394'
candidate = dest / 'PhotonCamera_395'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.94-save-reason'], 'Unexpected 3.94 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.95-render-perf', '3.94-save-reason')
assert fingerprint(inventory(candidate)) == pins['3.95-render-perf'], 'Unexpected 3.95 candidate'
