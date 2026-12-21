"""4.80: an M10-R white balance test, off by default. With the switch on (M10-R settings, Advanced, Diagnostics and comparisons), each M10-R Auto JPEG also saves up to two extra JPEGs from the same RAW: B with the phone's tint, C with lamp-lit scenes moved towards neutral. With the switch off, rendering is unchanged. On top of the verified 4.79 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.80-m10r-white-test'
PARENT = '4.79-m9-queue-keepalive'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rwhitetest480'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_479.py', dest], check=True)
parent = dest / 'PhotonCamera_479'
candidate = dest / 'PhotonCamera_480'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.79 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.80 candidate'
print('Verified 4.80 candidate', pins[VERSION])
