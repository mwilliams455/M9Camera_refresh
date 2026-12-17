"""Apply the 4.60 M10-R still-sidecar CCT probe to the verified 4.59 build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcct460'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_459.py', dest], check=True)
parent = dest / 'PhotonCamera_459'
candidate = dest / 'PhotonCamera_460'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.59-m10r-dusk-limit'], 'Unexpected 4.59 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.60-m10r-cct-probe', '4.59-m10r-dusk-limit')
assert fingerprint(inventory(candidate)) == pins['4.60-m10r-cct-probe'], 'Unexpected 4.60 candidate'
