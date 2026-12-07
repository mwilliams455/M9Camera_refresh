"""Build 3.97 from 3.96 with M10-R RAW and colour processing optimizations."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rrender397'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_396.py', dest], check=True)
parent = dest / 'PhotonCamera_396'
candidate = dest / 'PhotonCamera_397'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.96-m10r-diagnostics'], 'Unexpected 3.96 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.97-m10r-render-perf', '3.96-m10r-diagnostics')
assert fingerprint(inventory(candidate)) == pins['3.97-m10r-render-perf'], 'Unexpected 3.97 candidate'
