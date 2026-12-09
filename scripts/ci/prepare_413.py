"""Build 4.13 from 4.12: the M9 colour photo lands on the planned exposure."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/meterlevel413'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_412.py', dest], check=True)
parent = dest / 'PhotonCamera_412'
candidate = dest / 'PhotonCamera_413'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.12-tone-placement'], 'Unexpected 4.12 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.13-meter-level', '4.12-tone-placement')
assert fingerprint(inventory(candidate)) == pins['4.13-meter-level'], 'Unexpected 4.13 candidate'
