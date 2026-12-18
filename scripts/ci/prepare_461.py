"""Compare M10-R preview timing in the 4.61 sidecar with the verified 4.60 renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rpreview461'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_460.py', dest], check=True)
parent = dest / 'PhotonCamera_460'
candidate = dest / 'PhotonCamera_461'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.60-m10r-cct-probe'], 'Unexpected 4.60 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.61-m10r-preview-probe', '4.60-m10r-cct-probe')
assert fingerprint(inventory(candidate)) == pins['4.61-m10r-preview-probe'], 'Unexpected 4.61 candidate'

# Read-only 4.62 preflight. The assembled 4.61 app and its checks stay intact.
import hashlib
next462 = dict(inventory(candidate))
assert next462['app/build.gradle'] == 'ce2e9ad94e9c223d6181050b6ce45496daaa271e2d4724c4fe96a65b4b051975'
gradle462 = (candidate / 'app/build.gradle').read_bytes()
for old, new in ((b'versionCode 27474', b'versionCode 27475'), (b'4.61-m10r-preview-probe', b'4.62-m10r-option-c-probe'), (b'M9Cam_4.61_M10RPreviewProbe-', b'M9Cam_4.62_M10ROptionCProbe-')):
    assert gradle462.count(old) == 1
    gradle462 = gradle462.replace(old, new)
next462['app/build.gradle'] = hashlib.sha256(gradle462).hexdigest()
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCamera2C.java' not in next462
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RCamera2C.java'] = 'c30d742921adc23050d723db3e26d4c29c2f57b3fd173e06505d58a56813733c'
assert next462.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RNativeRenderer.java') == '4651c70a8a903e8b981cd15853e3db231443b23a507bb3ee91e96dd94b8d3980'
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RNativeRenderer.java'] = '5ad89914a0d957dfdad110922ca32cbd975ef9bb616bbc7c827478025be7418d'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462.java' not in next462
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462.java'] = 'dabceb30a56c4e720365a560c945fd7fc34dcf489342208dd7eee1c664b162cc'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RRetryC.java' not in next462
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RRetryC.java'] = '77c32ebb11a16988bbb2eeadaa56bf9c8caf7afd1bf08d78ae281a5f3423890c'
assert next462.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbReferenceTrial.java') == '3fcf8bcc7ecfc8254e98b6b08558ece5b932ee8e4b8f68d74bc4488050ca6db6'
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbReferenceTrial.java'] = 'dfff13bad1614d4f5263a4fe7c2f278a156f6460677e639b57d574e4f42d78bd'
assert next462.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbSelector3Y.java') == 'f5d4c7d7b714780b6e1466932f713e47bfa29b5d7bb5a2890714806fa725593f'
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbSelector3Y.java'] = '78772f99b0fb85493e9a3395d75cb41eceece52a0c00c50a41429a45d2f5d527'
assert next462.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbShadow3Y.java') == '38ea4a67e8f67d95eca3f6ed3f7ce41d52936cd23c24f9d1136abcce29318cf8'
next462['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RWbShadow3Y.java'] = '6daa8c40917652f7a2b718a4fdf3d9278d020ebffe350bf7cfdc26e00ec26ddb'
assert 'app/src/test/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462Test.java' not in next462
next462['app/src/test/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462Test.java'] = '2ce195a78cc7d45368def0aa4199f38d2fd81dfa8ba98506e78243b322aa2ec1'
print('M10R_462_GRADLE', next462['app/build.gradle'], flush=True)
print('M10R_462_INVENTORY', fingerprint(next462), flush=True)
