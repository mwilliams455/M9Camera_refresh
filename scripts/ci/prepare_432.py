"""Build the M9 lamp warmth refitted on neutral grey-card patches on the 4.31 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lampwarmth432'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_431.py', dest], check=True)
parent = dest / 'PhotonCamera_431'
candidate = dest / 'PhotonCamera_432'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.31-m10r-chart-off'], 'Unexpected 4.31 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.32-lamp-warmth', '4.31-m10r-chart-off')
assert fingerprint(inventory(candidate)) == pins['4.32-lamp-warmth'], 'Unexpected 4.32 candidate'
