"""4.72: M9 yellow fix refit: the daylight lift adds richness and keeps hue (gain 0.35, 2 degree turn). On top of the verified 4.71 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.72-m9-yellow-refit'
PARENT = '4.71-m9-plain-meter'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m9yellow472'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_471.py', dest], check=True)
parent = dest / 'PhotonCamera_471'
candidate = dest / 'PhotonCamera_472'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.71 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.72 candidate'
print('Verified 4.72 candidate', pins[VERSION])
