"""Build the M10-R fixed look (chart colour always on, no switch) on the 4.29 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rlookfixed430'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_429.py', dest], check=True)
parent = dest / 'PhotonCamera_429'
candidate = dest / 'PhotonCamera_430'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.29-m9-golden-half'], 'Unexpected 4.29 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.30-m10r-look-fixed', '4.29-m9-golden-half')
assert fingerprint(inventory(candidate)) == pins['4.30-m10r-look-fixed'], 'Unexpected 4.30 candidate'
