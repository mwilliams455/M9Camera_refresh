"""Apply the 4.45 live camera accents and Shooting Controls to verified 4.44."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/accents445'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_444.py', dest], check=True)
parent = dest / 'PhotonCamera_444'
candidate = dest / 'PhotonCamera_445'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.44-crash-recovery'], 'Unexpected 4.44 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.45-live-accents', '4.44-crash-recovery')
assert fingerprint(inventory(candidate)) == pins['4.45-live-accents'], 'Unexpected 4.45 candidate'
