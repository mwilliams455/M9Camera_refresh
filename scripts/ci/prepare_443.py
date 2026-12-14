"""Apply the PhotonCamera 64b1bd6 gallery changes to 4.42."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/gallery443'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_442.py', dest], check=True)
parent = dest / 'PhotonCamera_442'
candidate = dest / 'PhotonCamera_443'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.42-gallery-compare'], 'Unexpected 4.42 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.43-gallery-exif', '4.42-gallery-compare')
assert fingerprint(inventory(candidate)) == pins['4.43-gallery-exif'], 'Unexpected 4.43 candidate'
