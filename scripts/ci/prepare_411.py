"""Build 4.11 from 4.10 with the M10-R firmware tone input level in place of TONECAL1A."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/toneinput411'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_410.py', dest], check=True)
parent = dest / 'PhotonCamera_410'
candidate = dest / 'PhotonCamera_411'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.10-sharp-parallel'], 'Unexpected 4.10 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.11-tone-input', '4.10-sharp-parallel')
assert fingerprint(inventory(candidate)) == pins['4.11-tone-input'], 'Unexpected 4.11 candidate'
