"""Build the optional M9 lamp-white fade and brightness guard on the 4.19 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lampwhite420'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_419.py', dest], check=True)
parent = dest / 'PhotonCamera_419'
candidate = dest / 'PhotonCamera_420'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.19-m9-lamp-white'], 'Unexpected 4.19 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.20-m9-lamp-white-fade', '4.19-m9-lamp-white')
assert fingerprint(inventory(candidate)) == pins['4.20-m9-lamp-white-fade'], 'Unexpected 4.20 candidate'
