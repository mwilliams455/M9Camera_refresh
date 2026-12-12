"""Build the M9 fixed look (sensor colour, golden browns and oranges always on, no switches) on the 4.27 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lookfixed428'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_427.py', dest], check=True)
parent = dest / 'PhotonCamera_427'
candidate = dest / 'PhotonCamera_428'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.27-m9-tint-auto'], 'Unexpected 4.27 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.28-m9-look-fixed', '4.27-m9-tint-auto')
assert fingerprint(inventory(candidate)) == pins['4.28-m9-look-fixed'], 'Unexpected 4.28 candidate'
