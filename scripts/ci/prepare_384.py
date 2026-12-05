"""Build 3.84 from 3.83 with camera inventory refresh and recoverable startup."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/camerastartup384'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_383.py', dest], check=True)
parent = dest / 'PhotonCamera_383'
candidate = dest / 'PhotonCamera_384'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['3.83-stream-resolution'], 'Unexpected 3.83 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '3.84-camera-startup', '3.83-stream-resolution')
assert fingerprint(inventory(candidate)) == pins['3.84-camera-startup'], 'Unexpected 3.84 candidate'
