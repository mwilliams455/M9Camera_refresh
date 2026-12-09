"""Build 4.10 from 4.09 with M9 sharpening run on all cores (same pixels)."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/sharpparallel410'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_409.py', dest], check=True)
parent = dest / 'PhotonCamera_409'
candidate = dest / 'PhotonCamera_410'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.09-tap-tracking'], 'Unexpected 4.09 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.10-sharp-parallel', '4.09-tap-tracking')
assert fingerprint(inventory(candidate)) == pins['4.10-sharp-parallel'], 'Unexpected 4.10 candidate'
