"""Build 4.14 from 4.13: the live view's M9 colour reading is moved into the photo renderer's terms."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/livebias414'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_413.py', dest], check=True)
parent = dest / 'PhotonCamera_413'
candidate = dest / 'PhotonCamera_414'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.13-meter-level'], 'Unexpected 4.13 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.14-live-bias', '4.13-meter-level')
assert fingerprint(inventory(candidate)) == pins['4.14-live-bias'], 'Unexpected 4.14 candidate'
