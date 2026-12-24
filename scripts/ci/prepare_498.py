"""4.98: Monochrom JPEGs are compressed straight from the finished picture and written once; RAW only saves photos again. On top of the verified 4.97 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.98-monochrom-jpeg'
PARENT = '4.97-m9-one-pass'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/monojpeg498'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_497.py', dest], check=True)
parent = dest / 'PhotonCamera_497'
candidate = dest / 'PhotonCamera_498'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.97 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.98 candidate'
# The workflow finds the APK by its file name only after the long build, so check the names here.
gradle = (candidate / 'app/build.gradle').read_text()
for name in (f"versionName '{VERSION}'", f'"M9Cam_{VERSION.split("-")[0]}_', 'versionCode 27511'):
    assert name in gradle, f'app/build.gradle does not carry {name}'
print('Verified 4.98 candidate', pins[VERSION])
