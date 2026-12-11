"""Build the optional M9 lamp-white test on the 4.18 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lampwhite419'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_418.py', dest], check=True)
parent = dest / 'PhotonCamera_418'
candidate = dest / 'PhotonCamera_419'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.18-m9-golden-browns'], 'Unexpected 4.18 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.19-m9-lamp-white', '4.18-m9-golden-browns')
assert fingerprint(inventory(candidate)) == pins['4.19-m9-lamp-white'], 'Unexpected 4.19 candidate'
