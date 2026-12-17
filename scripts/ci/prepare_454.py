"""Build the M10-R daylight Auto preview and capture test stage."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rdaylight454'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_453.py', dest], check=True)
parent = dest / 'PhotonCamera_453'
candidate = dest / 'PhotonCamera_454'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.53-m10r-warm-auto'], 'Unexpected 4.53 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.54-m10r-daylight', '4.53-m10r-warm-auto')
assert fingerprint(inventory(candidate)) == pins['4.54-m10r-daylight'], 'Unexpected 4.54 candidate'

# Test branch only. Compute the two 4.55 host file pins from this verified reconstruction.
import hashlib
import re
import difflib
gradle = (candidate / 'app/build.gradle').read_bytes()
for old, new in [(b'versionCode 27467', b'versionCode 27468'),
                 (b'4.54-m10r-daylight', b'4.55-m10r-shade'),
                 (b'M9Cam_4.54_M10RDaylight-', b'M9Cam_4.55_M10RShade-')]:
    assert gradle.count(old) == 1
    gradle = gradle.replace(old, new)
print('M9_GRADLE_455', hashlib.sha256(gradle).hexdigest())
path = 'app/src/main/java/com/particlesdevs/photoncamera/ui/camera/CameraFragment.java'
old = (candidate / path).read_bytes()
m = re.search(rb'(?m)^ +(?:private |public |protected )?(?:static )?String calculateWhitebalanceString\([^)]*\)\s*\{', old)
if m:
    start = old.rfind(b'\n', 0, m.start()) + 1
    point = old.find(b'SENSOR_NEUTRAL_COLOR_POINT', m.end(), m.end()+2600)
    if point > 0 and b'Rational' in old[old.rfind(b'\n',0,point)+1:point]:
        start = old.rfind(b'\n', 0, point) + 1
    else:
        start = old.index(b'\n',m.end())+1
    indent = re.match(b' *', old[start:]).group()
    block = (indent + b'String drawn455 = com.particlesdevs.photoncamera.m10r.M10RPreviewColour1A.drawnLabel455();\n'
             + indent + b'if (drawn455 != null) return drawn455;\n')
    updated = old[:start]+block+old[start:]
    print('M9_HUD_455', hashlib.sha256(updated).hexdigest())
    for line in difflib.unified_diff(old.decode().splitlines(), updated.decode().splitlines(),
                                     fromfile='a/'+path, tofile='b/'+path, lineterm=''):
        print('M9_HUNK_455', repr(line))
else:
    print('M9_HUD_455', 'check method signature')
