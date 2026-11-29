"""Reconstruct the exact 3.66 source before applying the dedicated zoom pane."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/zoompane367'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_366.py', dest], check=True)
parent = dest / 'PhotonCamera_366'
candidate = dest / 'PhotonCamera_367'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.66-manualrail'], 'Unexpected 3.66 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'zoompane367', '3.67-zoompane', '3.66-manualrail')
assert fingerprint(inventory(candidate)) == pins['3.67-zoompane'], 'Unexpected 3.67 candidate'
