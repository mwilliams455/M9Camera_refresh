"""4.76: test setting that runs the M9 colour render's RAW noise filter on the GPU (OpenGL ES 3.1 compute shader). Pixels whose value lies within the GPU's own error bound of a rounding boundary are recomputed exactly on the processor, so every choice gives the photo of 4.75; a sparse exact sample guards each photo, and a checked mode compares every pixel. On top of the verified 4.75 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.76-m9-gpu-noise-test'
PARENT = '4.75-m9-late-pair'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/gpunoise476'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_475.py', dest], check=True)
parent = dest / 'PhotonCamera_475'
candidate = dest / 'PhotonCamera_476'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.75 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.76 candidate'
print('Verified 4.76 candidate', pins[VERSION])
