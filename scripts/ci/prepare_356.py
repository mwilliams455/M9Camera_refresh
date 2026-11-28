"""Reconstruct the exact 3.55 source before applying the 3.56 meter-timing patch."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/metertiming356'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_355.py', dest], check=True)
parent = dest / 'PhotonCamera_355'
candidate = dest / 'PhotonCamera_356'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.55-quickhold'], 'Unexpected 3.55 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'metertiming356', '3.56-metertiming', '3.55-quickhold')
assert fingerprint(inventory(candidate)) == pins['3.56-metertiming'], 'Unexpected 3.56 candidate'
