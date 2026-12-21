"""4.79: M10-R Auto white balance test. A switch, off by default, saves up to two extra JPEGs of each M10-R Auto photo from the same RAW: B keeps the white's temperature and takes the phone white's tint, C is B with lamp-lit rooms balanced towards neutral (patches/m10rwhitetest479/README.md). Photos, DNGs and live view are unchanged with the switch off. On top of the verified 4.78 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.79-m10r-white-test'
PARENT = '4.78-m9-dng-tag-once'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rwhitetest479'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_478.py', dest], check=True)
parent = dest / 'PhotonCamera_478'
candidate = dest / 'PhotonCamera_479'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.78 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.79 candidate'
print('Verified 4.79 candidate', pins[VERSION])
