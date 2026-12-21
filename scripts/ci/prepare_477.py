"""4.77: the M9 colour step (block colour render) hands rows out 16 at a time to whichever core is free, and writes rotated pixels in contiguous runs. Every pixel and statistic is the same as 4.76 (patches/colourcores477/host/colour_parity477.cpp). On top of the verified 4.76 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.77-m9-colour-cores'
PARENT = '4.76-m9-gpu-noise-test'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/colourcores477'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_476.py', dest], check=True)
parent = dest / 'PhotonCamera_476'
candidate = dest / 'PhotonCamera_477'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.76 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.77 candidate'
print('Verified 4.77 candidate', pins[VERSION])
