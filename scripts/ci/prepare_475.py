"""4.75: M9 colour live meter and tone readings at 50 MP: a reading drawn while the camera data trails its frame (0.27–0.46 s at 50 MP on the 15 Ultra) waits up to 1 s for that frame's own camera data, and is used, exactly paired, only if that data has the exposure and white balance the reading was drawn with. 12.5 MP is unchanged. On top of the verified 4.74 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.75-m9-late-pair'
PARENT = '4.74-m9-settings-fixed'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/latepair475'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_474.py', dest], check=True)
parent = dest / 'PhotonCamera_474'
candidate = dest / 'PhotonCamera_475'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.74 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.75 candidate'
print('Verified 4.75 candidate', pins[VERSION])
