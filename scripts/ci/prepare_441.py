"""Apply PhotonCamera 76d0ee1 to the three viewfinder blur targets on 4.40."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/viewfinderblur441'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_440.py', dest], check=True)
parent = dest / 'PhotonCamera_440'
candidate = dest / 'PhotonCamera_441'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.40-continuous-zoom'], 'Unexpected 4.40 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.41-viewfinder-blur', '4.40-continuous-zoom')
assert fingerprint(inventory(candidate)) == pins['4.41-viewfinder-blur'], 'Unexpected 4.41 candidate'
