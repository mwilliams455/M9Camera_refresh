"""Apply the 4.60 M10-R still-sidecar CCT probe to the verified 4.59 build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/m10rcct460'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_459.py', dest], check=True)
parent = dest / 'PhotonCamera_459'
candidate = dest / 'PhotonCamera_460'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.59-m10r-dusk-limit'], 'Unexpected 4.59 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.60-m10r-cct-probe', '4.59-m10r-dusk-limit')
assert fingerprint(inventory(candidate)) == pins['4.60-m10r-cct-probe'], 'Unexpected 4.60 candidate'

# Read-only version and inventory check for 4.61. Keep the assembled 4.60
# source intact. Only the two new fingerprints are printed.
import hashlib
next461 = dict(inventory(candidate))
assert next461['app/build.gradle'] == '31cc676cf810f0f8579c9f9d4c76f9c6918712fc241fd314b4427d70fbf4b7a7'
gradle461 = (candidate / 'app/build.gradle').read_bytes()
for old, new in (
    (b'versionCode 27473', b'versionCode 27474'),
    (b'4.60-m10r-cct-probe', b'4.61-m10r-preview-probe'),
    (b'M9Cam_4.60_M10RCctProbe-', b'M9Cam_4.61_M10RPreviewProbe-'),
):
    assert gradle461.count(old) == 1
    gradle461 = gradle461.replace(old, new)
next461['app/build.gradle'] = hashlib.sha256(gradle461).hexdigest()
assert next461.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RAutoWhite449.java') == '5cf2ad2eea0e2b7ce2d9452f61517d4fd1166bf0ad8c22e7cd779a95f17ab2b6'
next461['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RAutoWhite449.java'] = 'f101248c51e9e4b4c7e67a4e0630b68eba66ef916d498d680c2e1d4a3a9e70b1'
assert next461.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RDisplay455.java') == 'fdf60ce3539985583e605efeee7208537f90c80d165cfd372b7c85e5e22dfb92'
next461['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RDisplay455.java'] = 'd273dad06c36c474f916f088b60683e5073e74e20e01f02d88526c4fc678b0a9'
assert next461.get('app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewColour1A.java') == 'ba20119b0ca3ee38b97ccd856d7a774eea3f2a4a21a6c24f945e89e88ffd980a'
next461['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewColour1A.java'] = '5e89a00eebee824deed5cd285fd21278b23b4f6a237e5585b425d52ce939be7b'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrace461.java' not in next461
next461['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrace461.java'] = 'a84ec867eafa888b9544d12b35493b00d34a9b6001052ed05c48ac76d51a86f4'
assert 'app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrial461.java' not in next461
next461['app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrial461.java'] = '87fef615aeb08538aa18973c8118db0a0954651865fb2c2afcc588106bf25bd3'
assert 'app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrial461Test.java' not in next461
next461['app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrial461Test.java'] = '6d0b26e9a2a17ac53eadb58ae81c448293067f72520a2288815166cbeda9f16e'
assert 'app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RTemporal461Test.java' not in next461
next461['app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RTemporal461Test.java'] = 'e17cdb9b0f3fd80466dee88854348916b0fed4ffe98872863a2669b4df074668'
print('M10R_461_GRADLE', next461['app/build.gradle'], flush=True)
print('M10R_461_INVENTORY', fingerprint(next461), flush=True)
