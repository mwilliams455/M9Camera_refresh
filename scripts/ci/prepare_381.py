"""Reconstruct M9Cam 3.81 with large-RAW memory work for M9, Monochrom and M10-R."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/largeraw381'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_380.py', dest], check=True)
parent = dest / 'PhotonCamera_380'
candidate = dest / 'PhotonCamera_381'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.80-m10r-spot-wb'], 'Unexpected 3.80 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.81-large-raw', '3.80-m10r-spot-wb')
assert fingerprint(inventory(candidate)) == pins['3.81-large-raw'], 'Unexpected 3.81 candidate'
