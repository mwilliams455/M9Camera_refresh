"""Build 4.09 from 4.08 with steadier tap-to-track autofocus."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/taptrack409'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_408.py', dest], check=True)
parent = dest / 'PhotonCamera_408'
candidate = dest / 'PhotonCamera_409'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.08-m10r-colour-timing'], 'Unexpected 4.08 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.09-tap-tracking', '4.08-m10r-colour-timing')
assert fingerprint(inventory(candidate)) == pins['4.09-tap-tracking'], 'Unexpected 4.09 candidate'
