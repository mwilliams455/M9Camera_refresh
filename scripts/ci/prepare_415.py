"""Build the M9 white balance presets on the 4.14 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/whitebalance415'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_414.py', dest], check=True)
parent = dest / 'PhotonCamera_414'
candidate = dest / 'PhotonCamera_415'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.14-live-bias'], 'Unexpected 4.14 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.15-m9-wb-presets', '4.14-live-bias')
assert fingerprint(inventory(candidate)) == pins['4.15-m9-wb-presets'], 'Unexpected 4.15 candidate'
