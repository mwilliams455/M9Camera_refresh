"""Keep the ported selector's own M10-R Auto answer on top of the verified 4.62 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rleica464'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_462.py', dest], check=True)
parent = dest / 'PhotonCamera_462'
candidate = dest / 'PhotonCamera_464'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.62-m10r-option-c-probe'], 'Unexpected 4.62 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.64-m10r-leica-auto', '4.62-m10r-option-c-probe')
assert fingerprint(inventory(candidate)) == pins['4.64-m10r-leica-auto'], 'Unexpected 4.64 candidate'
