"""Build adaptive still lens changes on verified 4.46B."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lens448'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_446.py', dest], check=True)
parent = dest / 'PhotonCamera_446'
candidate = dest / 'PhotonCamera_448'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.46B-gallery-logs'], 'Unexpected 4.46B parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.48-adaptive-lens', '4.46B-gallery-logs')
assert fingerprint(inventory(candidate)) == pins['4.48-adaptive-lens'], 'Unexpected 4.48 candidate'
