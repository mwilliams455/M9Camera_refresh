"""4.78: the DNG writer stores each tag once; a later write of the same tag replaces the earlier one, so a 50 MP photo whose ISO was pushed carries one ISO tag (the recorded ISO) and the Leica look embeds again. Byte-identical DNGs otherwise (patches/dngtagonce478/host). On top of the verified 4.77 source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

VERSION = '4.78-m9-dng-tag-once'
PARENT = '4.77-m9-colour-cores'

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/dngtagonce478'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_477.py', dest], check=True)
parent = dest / 'PhotonCamera_477'
candidate = dest / 'PhotonCamera_478'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins[PARENT], 'Unexpected 4.77 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, VERSION, PARENT)
assert fingerprint(inventory(candidate)) == pins[VERSION], 'Unexpected 4.78 candidate'
print('Verified 4.78 candidate', pins[VERSION])
