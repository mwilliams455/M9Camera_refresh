"""Apply 4.48L Live zoom to the verified 4.56 M10-R preview and capture build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rzoom457'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_456.py', dest], check=True)
parent = dest / 'PhotonCamera_456'
candidate = dest / 'PhotonCamera_457'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.56-m10r-daylight-guard'], 'Unexpected 4.56 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.57-m10r-zoom', '4.56-m10r-daylight-guard')
assert fingerprint(inventory(candidate)) == pins['4.57-m10r-zoom'], 'Unexpected 4.57 candidate'
