"""Reconstruct 3.70 and apply the 3.72 shooting controls."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/shootingcontrols372'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_370.py', dest], check=True)
parent = dest / 'PhotonCamera_370'
candidate = dest / 'PhotonCamera_372'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.70-camregistry'], 'Unexpected 3.70 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.72-shootingcontrols', '3.70-camregistry')
assert fingerprint(inventory(candidate)) == pins['3.72-shootingcontrols'], 'Unexpected 3.72 candidate'
