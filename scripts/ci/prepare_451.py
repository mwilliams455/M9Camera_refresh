"""Keep M10-R preview colour and exposure stable across metadata and highlight transitions."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rpreview451'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_450.py', dest], check=True)
parent = dest / 'PhotonCamera_450'
candidate = dest / 'PhotonCamera_451'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.50-m10r-wb-stability'], 'Unexpected 4.50 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.51-m10r-preview-continuity', '4.50-m10r-wb-stability')
assert fingerprint(inventory(candidate)) == pins['4.51-m10r-preview-continuity'], 'Unexpected 4.51 candidate'

# Determine the immutable version-only pin before staging the 4.52 changes.
import hashlib
b = (candidate / 'app/build.gradle').read_bytes()
for old, new in [(b"27464", b"27465"),
                 (b"4.51-m10r-preview-continuity", b"4.52-m10r-neutral-wb"),
                 (b"4.51_M10RPreview", b"4.52_M10RNeutralWB")]:
    assert b.count(old)==1
    b=b.replace(old,new)
print("AWB 452 Gradle SHA-256", hashlib.sha256(b).hexdigest(), flush=True)
