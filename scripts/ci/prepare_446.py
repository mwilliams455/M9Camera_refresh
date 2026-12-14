"""Add on-demand recent log sharing to verified 4.45."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/logs446'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_445.py', dest], check=True)
parent = dest / 'PhotonCamera_445'
candidate = dest / 'PhotonCamera_446'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.45-live-accents'], 'Unexpected 4.45 parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.46-recent-logs', '4.45-live-accents')
assert fingerprint(inventory(candidate)) == pins['4.46-recent-logs'], 'Unexpected 4.46 candidate'

# Preserve the tested 4.46 source as a separately verified intermediate stage.
fix = REPO / 'patches/quiet446a'
fix_pins = json.loads((fix / 'source-fingerprints.json').read_text())
assert fix_pins['4.46-recent-logs'] == pins['4.46-recent-logs'], 'Unexpected 4.46 base'
apply_exposure_stage(candidate, dest / 'verification', fix.name, '4.46A-quiet-logs', '4.46-recent-logs')
assert fingerprint(inventory(candidate)) == fix_pins['4.46A-quiet-logs'], 'Unexpected 4.46A candidate'

# Apply the gallery launcher and exposure log cleanup to verified 4.46A.
cleanup = REPO / 'patches/cleanup446b'
cleanup_pins = json.loads((cleanup / 'source-fingerprints.json').read_text())
assert cleanup_pins['4.46A-quiet-logs'] == fix_pins['4.46A-quiet-logs'], 'Unexpected 4.46A base'
apply_exposure_stage(candidate, dest / 'verification', cleanup.name, '4.46B-gallery-logs', '4.46A-quiet-logs')
assert fingerprint(inventory(candidate)) == cleanup_pins['4.46B-gallery-logs'], 'Unexpected 4.46B candidate'
