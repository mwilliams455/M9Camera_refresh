"""Build the optional M10-R chart colour test on the 4.16 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/chartcolour417'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_416.py', dest], check=True)
parent = dest / 'PhotonCamera_416'
candidate = dest / 'PhotonCamera_417'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.16-m9-datasheet-colour'], 'Unexpected 4.16 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.17-m10r-chart-colour', '4.16-m9-datasheet-colour')
assert fingerprint(inventory(candidate)) == pins['4.17-m10r-chart-colour'], 'Unexpected 4.17 candidate'
