"""Build the optional M9 data-sheet sensor colour test on the 4.15 source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/datasheetcolour416'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_415.py', dest], check=True)
parent = dest / 'PhotonCamera_415'
candidate = dest / 'PhotonCamera_416'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.15-m9-wb-presets'], 'Unexpected 4.15 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.16-m9-datasheet-colour', '4.15-m9-wb-presets')
assert fingerprint(inventory(candidate)) == pins['4.16-m9-datasheet-colour'], 'Unexpected 4.16 candidate'
