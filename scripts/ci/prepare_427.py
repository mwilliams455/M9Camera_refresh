"""Build the M9 automatic phone tint (always on, from three readings, no switch) on the 4.26 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/tintauto427'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_426.py', dest], check=True)
parent = dest / 'PhotonCamera_426'
candidate = dest / 'PhotonCamera_427'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.26-m9-scene-white'], 'Unexpected 4.26 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.27-m9-tint-auto', '4.26-m9-scene-white')
assert fingerprint(inventory(candidate)) == pins['4.27-m9-tint-auto'], 'Unexpected 4.27 candidate'
