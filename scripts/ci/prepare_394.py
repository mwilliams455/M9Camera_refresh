"""Build 3.94 from 3.93: the save-issue dialog says why."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/savereason394'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_393.py', dest], check=True)
parent = dest / 'PhotonCamera_393'
candidate = dest / 'PhotonCamera_394'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.93-render-perf'], 'Unexpected 3.93 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.94-save-reason', '3.93-render-perf')
assert fingerprint(inventory(candidate)) == pins['3.94-save-reason'], 'Unexpected 3.94 candidate'
