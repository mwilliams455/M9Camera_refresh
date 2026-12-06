"""Build 3.98 from 3.97 with a bounded M10-R DNG writer handoff."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdnghandoff398'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_397.py', dest], check=True)
parent = dest / 'PhotonCamera_397'
candidate = dest / 'PhotonCamera_398'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.97-m10r-render-perf'], 'Unexpected 3.97 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.98-m10r-dng-handoff', '3.97-m10r-render-perf')
assert fingerprint(inventory(candidate)) == pins['3.98-m10r-dng-handoff'], 'Unexpected 3.98 candidate'
