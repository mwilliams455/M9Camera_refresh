"""Apply the 4.59 M10-R Auto dusk limit to the verified 4.58 build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rrange459'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_458.py', dest], check=True)
parent = dest / 'PhotonCamera_458'
candidate = dest / 'PhotonCamera_459'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.58-m10r-mixed-light'], 'Unexpected 4.58 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.59-m10r-dusk-limit', '4.58-m10r-mixed-light')
assert fingerprint(inventory(candidate)) == pins['4.59-m10r-dusk-limit'], 'Unexpected 4.59 candidate'

# Read-only preflight for 4.60. Calculate the version edit and inventory delta
# from the verified 4.59 inputs without writing to the assembled app.
import hashlib
before460 = inventory(candidate)
expected460 = dict(before460)
gradle460 = (candidate / 'app/build.gradle').read_bytes()
for old, new in (
    (b'versionCode 27472', b'versionCode 27473'),
    (b'4.59-m10r-dusk-limit', b'4.60-m10r-cct-probe'),
    (b'M9Cam_4.59_M10RDuskLimit-', b'M9Cam_4.60_M10RCctProbe-'),
):
    assert gradle460.count(old) == 1
    gradle460 = gradle460.replace(old, new)
expected460['app/build.gradle'] = hashlib.sha256(gradle460).hexdigest()
assert before460.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWhiteBalanceDiagnostics1D.java') == '109e9d1c21ede5f86be6a050c49dde40a979836f284081f0d84de417783e3814'
expected460['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWhiteBalanceDiagnostics1D.java'] = 'f49ef90187fb13c91ce7ae22786138d9ff7836d895b0109a6c353fc7bc8dde6f'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCctDiagnostics.java' not in before460
expected460['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCctDiagnostics.java'] = '3ca15f1d4102c58eb265ea2eb5891b3acc7ca46311453f034529585819433e08'
assert 'app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RCct460Test.java' not in before460
expected460['app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RCct460Test.java'] = '42e5106406ec83b8438928fdf9dabe1d4fe81e31411119a027fd6072317a80bd'
print('M10R_460_GRADLE', expected460['app/build.gradle'], flush=True)
print('M10R_460_INVENTORY', fingerprint(expected460), flush=True)
