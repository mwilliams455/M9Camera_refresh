"""Build 3.91 from 3.90: a photograph's DNG reports the ISO its JPEG reports."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/isotag391'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_390.py', dest], check=True)
parent = dest / 'PhotonCamera_390'
candidate = dest / 'PhotonCamera_391'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.90-iso-push'], 'Unexpected 3.90 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.91-iso-tag', '3.90-iso-push')
assert fingerprint(inventory(candidate)) == pins['3.91-iso-tag'], 'Unexpected 3.91 candidate'
