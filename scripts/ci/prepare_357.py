"""Reconstruct the exact 3.56 source before applying the 3.57 fast-recovery patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/fastrecover357'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_356.py', dest], check=True)
parent = dest / 'PhotonCamera_356'
candidate = dest / 'PhotonCamera_357'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.56-metertiming'], 'Unexpected 3.56 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'fastrecover357', '3.57-fastrecover', '3.56-metertiming')
assert fingerprint(inventory(candidate)) == pins['3.57-fastrecover'], 'Unexpected 3.57 candidate'
