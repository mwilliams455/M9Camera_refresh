"""Build the Monochrom meter level fix (photo lands on its planned exposure) on the 4.33 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monometerlevel434'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_433.py', dest], check=True)
parent = dest / 'PhotonCamera_433'
candidate = dest / 'PhotonCamera_434'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.33-mono-grey'], 'Unexpected 4.33 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.34-mono-meter-level', '4.33-mono-grey')
assert fingerprint(inventory(candidate)) == pins['4.34-mono-meter-level'], 'Unexpected 4.34 candidate'
