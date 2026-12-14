"""Apply the PhotonCamera de283ac crash recovery to 4.43."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/recovery444'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_443.py', dest], check=True)
parent = dest / 'PhotonCamera_443'
candidate = dest / 'PhotonCamera_444'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.43-gallery-exif'], 'Unexpected 4.43 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.44-crash-recovery', '4.43-gallery-exif')
assert fingerprint(inventory(candidate)) == pins['4.44-crash-recovery'], 'Unexpected 4.44 candidate'
