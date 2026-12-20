"""4.74: M9 test settings made permanent: the yellow fix is every M9 colour photo's colour (one JPEG, no A/B pair) and is shown in the live view; the backlight rule and the plain M9 meter are always on in M9 colour mode; the lamp comparison and warmth list are removed at Full warmth. The five test switches are gone. On top of the verified 4.73 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.74-m9-settings-fixed'
PARENT = '4.73-crash-capture'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/settingsfixed474'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_473.py', dest], check=True)
parent = dest / 'PhotonCamera_473'
candidate = dest / 'PhotonCamera_474'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.73 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.74 candidate'
print('Verified 4.74 candidate', pins[VERSION])
