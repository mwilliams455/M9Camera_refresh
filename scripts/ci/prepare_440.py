"""Use one optical range for wheel, pinch, presets and physical lens shortcuts."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/continuouszoom440'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_439.py', dest], check=True)
parent = dest / 'PhotonCamera_439'
candidate = dest / 'PhotonCamera_440'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.39-auto-lens'], 'Unexpected 4.39 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.40-continuous-zoom', '4.39-auto-lens')
assert fingerprint(inventory(candidate)) == pins['4.40-continuous-zoom'], 'Unexpected 4.40 candidate'
