"""Build Monochrom centre-weighted metering on the 4.34 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monocentremeter435'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_434.py', dest], check=True)
parent = dest / 'PhotonCamera_434'
candidate = dest / 'PhotonCamera_435'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.34-mono-meter-level'], 'Unexpected 4.34 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.35-mono-centre-meter', '4.34-mono-meter-level')
assert fingerprint(inventory(candidate)) == pins['4.35-mono-centre-meter'], 'Unexpected 4.35 candidate'
