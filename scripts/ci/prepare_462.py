"""Observe Option C and guarded retries on top of the verified 4.61 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10roptionc462'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_461.py', dest], check=True)
parent = dest / 'PhotonCamera_461'
candidate = dest / 'PhotonCamera_462'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.61-m10r-preview-probe'], 'Unexpected 4.61 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.62-m10r-option-c-probe', '4.61-m10r-preview-probe')
assert fingerprint(inventory(candidate)) == pins['4.62-m10r-option-c-probe'], 'Unexpected 4.62 candidate'

# Calculate 4.63 fingerprints in memory after the unmodified source verification.
import hashlib
next463 = dict(inventory(candidate))
assert next463['app/build.gradle'] == 'ebd771a370c735084061216e85f6a5f235aa834104dab4fbd5daca68f696a997'
gradle463 = (candidate / 'app/build.gradle').read_bytes()
for old, new in ((b'versionCode 27475', b'versionCode 27476'), (b'4.62-m10r-option-c-probe', b'4.63-m10r-cycle-rescue'), (b'M9Cam_4.62_M10ROptionCProbe-', b'M9Cam_4.63_M10RCycleRescue-')):
    assert gradle463.count(old) == 1
    gradle463 = gradle463.replace(old, new)
next463['app/build.gradle'] = hashlib.sha256(gradle463).hexdigest()
assert next463.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RAutoWhite449.java') == 'f101248c51e9e4b4c7e67a4e0630b68eba66ef916d498d680c2e1d4a3a9e70b1'
next463['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RAutoWhite449.java'] = '27a230fd25dfbdf4660bd458d800a098da69d25338fc6f786f51122f6ee060b1'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCycleRescue463.java' not in next463
next463['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCycleRescue463.java'] = 'a87967f9d7548bfcddff3c98e3e6385c57999b0de163b3636049f5fc3af51433'
assert next463.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RNativeRenderer.java') == '5ad89914a0d957dfdad110922ca32cbd975ef9bb616bbc7c827478025be7418d'
next463['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RNativeRenderer.java'] = '99184ce7f2943ec74a89028fe6b0e015360637a3e51a6c89231bbb626246d24f'
assert next463.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462.java') == 'dabceb30a56c4e720365a560c945fd7fc34dcf489342208dd7eee1c664b162cc'
next463['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462.java'] = 'c23cc5f03aa22e16d1ba3123b940b117b2f2a66571b647c8e60a54a61af3114a'
assert next463.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbShadow3Y.java') == '6daa8c40917652f7a2b718a4fdf3d9278d020ebffe350bf7cfdc26e00ec26ddb'
next463['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbShadow3Y.java'] = '7a2d30a227c6db3338095912d50b795ccda2a13b9a8e131f02b6e2688d588472'
assert 'app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RCycleRescue463Test.java' not in next463
next463['app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RCycleRescue463Test.java'] = '13c34ed8fe0f72ee23974d9230b72d82df3e1db4b9921b3d2cb3328d7fdbb4c8'
print('M10R_463_GRADLE', next463['app/build.gradle'], flush=True)
print('M10R_463_INVENTORY', fingerprint(next463), flush=True)
