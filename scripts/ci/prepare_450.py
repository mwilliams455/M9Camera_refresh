"""Stabilise M10-R preview white balance against the verified 4.49 capture path."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rstable450'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_449.py', dest], check=True)
parent = dest / 'PhotonCamera_449'
candidate = dest / 'PhotonCamera_450'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.49-m10r-auto-wb'], 'Unexpected 4.49 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.50-m10r-wb-stability', '4.49-m10r-auto-wb')
assert fingerprint(inventory(candidate)) == pins['4.50-m10r-wb-stability'], 'Unexpected 4.50 candidate'

# Reproducible preview investigation from the pinned parent.
import hashlib
projected=(candidate/'app/build.gradle').read_text()
for old,new in [('versionCode 27463','versionCode 27464'),('4.50-m10r-wb-stability','4.51-m10r-preview-continuity'),('M9Cam_4.50_M10RStableWB-', 'M9Cam_4.51_M10RPreview-')]:
    assert projected.count(old)==1
    projected=projected.replace(old,new)
sha=hashlib.sha256(projected.encode()).hexdigest()
print('AWB 451 Gradle SHA-256',sha,flush=True)
out=REPO/'ci-reports/golden/preview451-parent'
out.mkdir(parents=True,exist_ok=True)
(out/'gradle.sha256').write_text(sha+'\n')
base=candidate/'app/src/main/java/com/particlesdevs/photoncamera'
for pattern in ['ui/camera/views/viewfinder/*.java','processing/opengl/preview/*.java','ui/camera/CameraFragment.java','m9/preview/M9GpuPreview2A.java','util/log/*.java','ui/camera/viewmodel/CameraFragmentViewModel.java','ui/camera/*Preview*.java']:
    for p in base.glob(pattern):
        destfile=out/p.relative_to(base)
        destfile.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,destfile)
