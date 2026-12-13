"""Build the Monochrom daylight grey weights fitted on two real M Monochrom charts on the 4.32 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monogrey433'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_432.py', dest], check=True)
parent = dest / 'PhotonCamera_432'
candidate = dest / 'PhotonCamera_433'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.32-lamp-warmth'], 'Unexpected 4.32 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.33-mono-grey', '4.32-lamp-warmth')
assert fingerprint(inventory(candidate)) == pins['4.33-mono-grey'], 'Unexpected 4.33 candidate'
