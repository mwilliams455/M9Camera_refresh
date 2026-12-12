"""Build the M9 scene white (auto white chosen by the scene, no switches) on the 4.25 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/scenewhite426'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_425.py', dest], check=True)
parent = dest / 'PhotonCamera_425'
candidate = dest / 'PhotonCamera_426'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.25-m9-auto-set'], 'Unexpected 4.25 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.26-m9-scene-white', '4.25-m9-auto-set')
assert fingerprint(inventory(candidate)) == pins['4.26-m9-scene-white'], 'Unexpected 4.26 candidate'
