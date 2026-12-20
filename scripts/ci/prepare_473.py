"""4.73: crash fix and crash capture: both packaged OpenMP copies are allowed, so an M9 photo taken while the networks warm up no longer aborts; native crash reports carry the app log and system log from before the crash; the newest day's log is copied out first. On top of the verified 4.72 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.73-crash-capture'
PARENT = '4.72-m9-yellow-refit'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/crashcapture473'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_472.py', dest], check=True)
parent = dest / 'PhotonCamera_472'
candidate = dest / 'PhotonCamera_473'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.72 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.73 candidate'
print('Verified 4.73 candidate', pins[VERSION])
