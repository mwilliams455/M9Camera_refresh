"""Compare M10-R preview timing in the 4.61 sidecar with the verified 4.60 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rpreview461'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_460.py', dest], check=True)
parent = dest / 'PhotonCamera_460'
candidate = dest / 'PhotonCamera_461'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.60-m10r-cct-probe'], 'Unexpected 4.60 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.61-m10r-preview-probe', '4.60-m10r-cct-probe')
assert fingerprint(inventory(candidate)) == pins['4.61-m10r-preview-probe'], 'Unexpected 4.61 candidate'
