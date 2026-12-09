"""Build 4.12 from 4.11: the M9 colour brightness decision moves from the photo to the exposure."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/toneplacement412'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_411.py', dest], check=True)
parent = dest / 'PhotonCamera_411'
candidate = dest / 'PhotonCamera_412'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.11-tone-input'], 'Unexpected 4.11 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.12-tone-placement', '4.11-tone-input')
assert fingerprint(inventory(candidate)) == pins['4.12-tone-placement'], 'Unexpected 4.12 candidate'
