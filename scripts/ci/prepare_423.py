"""Build the optional M9 oranges test on the 4.22 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/oranges423'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_422.py', dest], check=True)
parent = dest / 'PhotonCamera_422'
candidate = dest / 'PhotonCamera_423'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.22-m9-phone-tint'], 'Unexpected 4.22 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.23-m9-oranges', '4.22-m9-phone-tint')
assert fingerprint(inventory(candidate)) == pins['4.23-m9-oranges'], 'Unexpected 4.23 candidate'
