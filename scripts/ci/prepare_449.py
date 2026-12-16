"""Build M10-R RAW auto white balance on the verified 4.48K lens path."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rawb449'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_448.py', dest], check=True)
parent = dest / 'PhotonCamera_448'
candidate = dest / 'PhotonCamera_449'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.48K-zoom-continuity'], 'Unexpected 4.48K parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.49-m10r-auto-wb', '4.48K-zoom-continuity')
assert fingerprint(inventory(candidate)) == pins['4.49-m10r-auto-wb'], 'Unexpected 4.49 candidate'
