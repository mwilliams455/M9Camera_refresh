"""Build 3.90 from 3.89: render a photograph at the sensitivity it asked for."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/isopush390'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_389.py', dest], check=True)
parent = dest / 'PhotonCamera_389'
candidate = dest / 'PhotonCamera_390'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.89-dng-shading'], 'Unexpected 3.89 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.90-iso-push', '3.89-dng-shading')
assert fingerprint(inventory(candidate)) == pins['3.90-iso-push'], 'Unexpected 3.90 candidate'
