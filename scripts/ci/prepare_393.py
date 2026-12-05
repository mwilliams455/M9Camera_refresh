"""Build 3.93 from 3.92: faster 50 MP M9 colour renders, same pictures."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/renderperf393'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_392.py', dest], check=True)
parent = dest / 'PhotonCamera_392'
candidate = dest / 'PhotonCamera_393'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.92-m10r-late-look'], 'Unexpected 3.92 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.93-render-perf', '3.92-m10r-late-look')
assert fingerprint(inventory(candidate)) == pins['3.93-render-perf'], 'Unexpected 3.93 candidate'
