"""Build 3.83 from the verified 3.82 sources with shared still RAW resolution selection."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/streamresolution383'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_382.py', dest], check=True)
parent = dest / 'PhotonCamera_382'
candidate = dest / 'PhotonCamera_383'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.82-large-raw'], 'Unexpected 3.82 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.83-stream-resolution', '3.82-large-raw')
assert fingerprint(inventory(candidate)) == pins['3.83-stream-resolution'], 'Unexpected 3.83 candidate'
