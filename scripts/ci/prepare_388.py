"""Build 3.88 from 3.87: save dark photographs whose RAW sits mostly on the black level."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/darksave388'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_387.py', dest], check=True)
parent = dest / 'PhotonCamera_387'
candidate = dest / 'PhotonCamera_388'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.87-fullres-save'], 'Unexpected 3.87 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.88-dark-save', '3.87-fullres-save')
assert fingerprint(inventory(candidate)) == pins['3.88-dark-save'], 'Unexpected 3.88 candidate'
