"""Build 4.04 from 4.03 with M10-R head-search eligibility diagnostics."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcadencereasons404'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_403.py', dest], check=True)
parent = dest / 'PhotonCamera_403'
candidate = dest / 'PhotonCamera_404'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.03-m10r-head-cadence'], 'Unexpected 4.03 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.04-m10r-cadence-reasons', '4.03-m10r-head-cadence')
assert fingerprint(inventory(candidate)) == pins['4.04-m10r-cadence-reasons'], 'Unexpected 4.04 candidate'
