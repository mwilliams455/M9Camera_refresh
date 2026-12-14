"""Add on-demand recent log sharing to verified 4.45."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/logs446'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_445.py', dest], check=True)
parent = dest / 'PhotonCamera_445'
candidate = dest / 'PhotonCamera_446'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.45-live-accents'], 'Unexpected 4.45 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.46-recent-logs', '4.45-live-accents')
assert fingerprint(inventory(candidate)) == pins['4.46-recent-logs'], 'Unexpected 4.46 candidate'
