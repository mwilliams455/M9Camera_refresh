"""Observe Option C and guarded retries on top of the verified 4.61 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10roptionc462'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_461.py', dest], check=True)
parent = dest / 'PhotonCamera_461'
candidate = dest / 'PhotonCamera_462'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.61-m10r-preview-probe'], 'Unexpected 4.61 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.62-m10r-option-c-probe', '4.61-m10r-preview-probe')
assert fingerprint(inventory(candidate)) == pins['4.62-m10r-option-c-probe'], 'Unexpected 4.62 candidate'
