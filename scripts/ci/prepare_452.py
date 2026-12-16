"""Refine warm M10-R Auto white estimates using consistent bright sensor measurements."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rneutral452'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_451.py', dest], check=True)
parent = dest / 'PhotonCamera_451'
candidate = dest / 'PhotonCamera_452'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.51-m10r-preview-continuity'], 'Unexpected 4.51 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.52-m10r-neutral-wb', '4.51-m10r-preview-continuity')
assert fingerprint(inventory(candidate)) == pins['4.52-m10r-neutral-wb'], 'Unexpected 4.52 candidate'

# Compute the version-only SHA on the verified parent before pinning 4.53.
import hashlib
b = (candidate / 'app/build.gradle').read_bytes()
for old, new in [(b"27465", b"27466"),
                 (b"4.52-m10r-neutral-wb", b"4.53-m10r-warm-auto"),
                 (b"4.52_M10RNeutralWB", b"4.53_M10RWarmAuto")]:
    assert b.count(old)==1
    b=b.replace(old,new)
print("AWB 453 Gradle SHA-256", hashlib.sha256(b).hexdigest(), flush=True)
