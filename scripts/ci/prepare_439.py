"""Start with automatic lens switching on, preserving saved switches and lens lock."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/autolens439'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_438.py', dest], check=True)
parent = dest / 'PhotonCamera_438'
candidate = dest / 'PhotonCamera_439'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.38-zoom-steps'], 'Unexpected 4.38 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.39-auto-lens', '4.38-zoom-steps')
assert fingerprint(inventory(candidate)) == pins['4.39-auto-lens'], 'Unexpected 4.39 candidate'
