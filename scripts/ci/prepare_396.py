"""Build 3.96 from 3.95 with opt-in M10-R capture timing diagnostics."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdiagnostics396'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_395.py', dest], check=True)
parent = dest / 'PhotonCamera_395'
candidate = dest / 'PhotonCamera_396'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.95-render-perf'], 'Unexpected 3.95 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.96-m10r-diagnostics', '3.95-render-perf')
assert fingerprint(inventory(candidate)) == pins['3.96-m10r-diagnostics'], 'Unexpected 3.96 candidate'
