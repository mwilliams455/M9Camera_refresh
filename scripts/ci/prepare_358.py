"""Reconstruct the exact 3.57 source before applying the 3.58 Monochrom meter-timing patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monotiming358'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_357.py', dest], check=True)
parent = dest / 'PhotonCamera_357'
candidate = dest / 'PhotonCamera_358'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.57-fastrecover'], 'Unexpected 3.57 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'monotiming358', '3.58-monotiming', '3.57-fastrecover')
assert fingerprint(inventory(candidate)) == pins['3.58-monotiming'], 'Unexpected 3.58 candidate'
