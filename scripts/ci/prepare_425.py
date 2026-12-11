"""Build the M9 auto white setup and lamp white self-check on the 4.24 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/autoset425'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_424.py', dest], check=True)
parent = dest / 'PhotonCamera_424'
candidate = dest / 'PhotonCamera_425'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.24-m9-auto-white'], 'Unexpected 4.24 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.25-m9-auto-set', '4.24-m9-auto-white')
assert fingerprint(inventory(candidate)) == pins['4.25-m9-auto-set'], 'Unexpected 4.25 candidate'
