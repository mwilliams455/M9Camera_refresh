"""4.79: more photographs may wait while Android reports free memory for another RAW and a render's working set (the 3.81 limits stay the minimum), and a foreground service with the existing save notification keeps accepted photographs saving after the camera screen is left. Rendering is unchanged. On top of the verified 4.78 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.79-m9-queue-keepalive'
PARENT = '4.78-m9-dng-tag-once'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/queuekeep479'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_478.py', dest], check=True)
parent = dest / 'PhotonCamera_478'
candidate = dest / 'PhotonCamera_479'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.78 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.79 candidate'
print('Verified 4.79 candidate', pins[VERSION])
