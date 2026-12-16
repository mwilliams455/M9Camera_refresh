"""Build M10-R RAW auto white balance on the verified 4.48K lens path."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rawb449'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_448.py', dest], check=True)
parent = dest / 'PhotonCamera_448'
candidate = dest / 'PhotonCamera_449'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.48K-zoom-continuity'], 'Unexpected 4.48K parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.49-m10r-auto-wb', '4.48K-zoom-continuity')
assert fingerprint(inventory(candidate)) == pins['4.49-m10r-auto-wb'], 'Unexpected 4.49 candidate'

# Record the 4.50 Gradle pin from the verified 4.49 parent.
import hashlib
projected=(candidate/'app/build.gradle').read_text()
for old,new in [('versionCode 27462','versionCode 27463'),('4.49-m10r-auto-wb','4.50-m10r-wb-stability'),('M9Cam_4.49_M10RAutoWB-', 'M9Cam_4.50_M10RStableWB-')]:
    assert projected.count(old)==1
    projected=projected.replace(old,new)
sha=hashlib.sha256(projected.encode()).hexdigest()
print('AWB 450 Gradle SHA-256',sha,flush=True)
out=REPO/'ci-reports/golden/wb450-parent'
out.mkdir(parents=True,exist_ok=True)
(out/'gradle.sha256').write_text(sha+'\n')
