"""Learn a phone-to-M10-R translation for lenses without a registered one, on top of the verified 4.64 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rautocal465'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_464.py', dest], check=True)
parent = dest / 'PhotonCamera_464'
candidate = dest / 'PhotonCamera_465'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.64-m10r-leica-auto'], 'Unexpected 4.64 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.65-m10r-auto-calibration', '4.64-m10r-leica-auto')
assert fingerprint(inventory(candidate)) == pins['4.65-m10r-auto-calibration'], 'Unexpected 4.65 candidate'
