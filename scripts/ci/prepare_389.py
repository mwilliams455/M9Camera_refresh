"""Build 3.89 from 3.88: correct lens shading across the whole 50 MP DNG."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/dngshading389'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_388.py', dest], check=True)
parent = dest / 'PhotonCamera_388'
candidate = dest / 'PhotonCamera_389'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.88-dark-save'], 'Unexpected 3.88 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.89-dng-shading', '3.88-dark-save')
assert fingerprint(inventory(candidate)) == pins['3.89-dng-shading'], 'Unexpected 3.89 candidate'
