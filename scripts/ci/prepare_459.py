"""Apply the 4.59 M10-R Auto dusk limit to the verified 4.58 build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rrange459'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_458.py', dest], check=True)
parent = dest / 'PhotonCamera_458'
candidate = dest / 'PhotonCamera_459'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.58-m10r-mixed-light'], 'Unexpected 4.58 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.59-m10r-dusk-limit', '4.58-m10r-mixed-light')
assert fingerprint(inventory(candidate)) == pins['4.59-m10r-dusk-limit'], 'Unexpected 4.59 candidate'
