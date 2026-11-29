"""Reconstruct the exact 3.67 source before applying the zoom metadata."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/zoommeta368'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_367.py', dest], check=True)
parent = dest / 'PhotonCamera_367'
candidate = dest / 'PhotonCamera_368'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.67-zoompane'], 'Unexpected 3.67 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', 'zoommeta368', '3.68-zoommeta', '3.67-zoompane')
assert fingerprint(inventory(candidate)) == pins['3.68-zoommeta'], 'Unexpected 3.68 candidate'
