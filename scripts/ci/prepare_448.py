"""Build adaptive still lens changes on verified 4.46B."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import fingerprint, inventory

dest = Path(sys.argv[1]).resolve()
stage = REPO / 'patches/lens448'
subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_446.py', dest], check=True)
parent = dest / 'PhotonCamera_446'
candidate = dest / 'PhotonCamera_448'
pins = json.loads((stage / 'source-fingerprints.json').read_text())
assert fingerprint(inventory(parent)) == pins['4.46B-gallery-logs'], 'Unexpected 4.46B parent'
shutil.copytree(parent, candidate, ignore=shutil.ignore_patterns('.git'))
apply_exposure_stage(candidate, dest / 'verification', stage.name, '4.48-adaptive-lens', '4.46B-gallery-logs')
assert fingerprint(inventory(candidate)) == pins['4.48-adaptive-lens'], 'Unexpected 4.48 candidate'

# 4.48A is a follow-up to the verified 4.48 adaptive switching stage.
startup = REPO / 'patches/preview448a'
startup_pins = json.loads((startup / 'source-fingerprints.json').read_text())
assert startup_pins['4.48-adaptive-lens'] == pins['4.48-adaptive-lens'], 'Unexpected 4.48 base'
apply_exposure_stage(candidate, dest / 'verification', startup.name, '4.48A-preview-startup', '4.48-adaptive-lens')
assert fingerprint(inventory(candidate)) == startup_pins['4.48A-preview-startup'], 'Unexpected 4.48A candidate'

handoff = REPO / 'patches/handoff448b'
handoff_pins = json.loads((handoff / 'source-fingerprints.json').read_text())
assert handoff_pins['4.48A-preview-startup'] == startup_pins['4.48A-preview-startup'], 'Unexpected 4.48A base'
apply_exposure_stage(candidate, dest / 'verification', handoff.name, '4.48B-zoom-handoff', '4.48A-preview-startup')
assert fingerprint(inventory(candidate)) == handoff_pins['4.48B-zoom-handoff'], 'Unexpected 4.48B candidate'

responsive = REPO / 'patches/responsive448c'
responsive_pins = json.loads((responsive / 'source-fingerprints.json').read_text())
assert responsive_pins['4.48B-zoom-handoff'] == handoff_pins['4.48B-zoom-handoff'], 'Unexpected 4.48B base'
apply_exposure_stage(candidate, dest / 'verification', responsive.name, '4.48C-responsive-zoom', '4.48B-zoom-handoff')
assert fingerprint(inventory(candidate)) == responsive_pins['4.48C-responsive-zoom'], 'Unexpected 4.48C candidate'

logical = REPO / 'patches/logical448d'
logical_pins = json.loads((logical / 'source-fingerprints.json').read_text())
assert logical_pins['4.48C-responsive-zoom'] == responsive_pins['4.48C-responsive-zoom'], 'Unexpected 4.48C base'
apply_exposure_stage(candidate, dest / 'verification', logical.name, '4.48D-logical-raw', '4.48C-responsive-zoom')
assert fingerprint(inventory(candidate)) == logical_pins['4.48D-logical-raw'], 'Unexpected 4.48D candidate'

physical = REPO / 'patches/physical448e'
physical_pins = json.loads((physical / 'source-fingerprints.json').read_text())
assert physical_pins['4.48D-logical-raw'] == logical_pins['4.48D-logical-raw'], 'Unexpected 4.48D base'
apply_exposure_stage(candidate, dest / 'verification', physical.name, '4.48E-physical-raw', '4.48D-logical-raw')
assert fingerprint(inventory(candidate)) == physical_pins['4.48E-physical-raw'], 'Unexpected 4.48E candidate'

calibration = REPO / 'patches/calibration448f'
calibration_pins = json.loads((calibration / 'source-fingerprints.json').read_text())
assert calibration_pins['4.48E-physical-raw'] == physical_pins['4.48E-physical-raw'], 'Unexpected 4.48E base'
apply_exposure_stage(candidate, dest / 'verification', calibration.name, '4.48F-switch-calibration', '4.48E-physical-raw')
assert fingerprint(inventory(candidate)) == calibration_pins['4.48F-switch-calibration'], 'Unexpected 4.48F candidate'

live = REPO / 'patches/live448g'
live_pins = json.loads((live / 'source-fingerprints.json').read_text())
assert live_pins['4.48F-switch-calibration'] == calibration_pins['4.48F-switch-calibration'], 'Unexpected 4.48F base'
apply_exposure_stage(candidate, dest / 'verification', live.name, '4.48G-live-zoom', '4.48F-switch-calibration')
assert fingerprint(inventory(candidate)) == live_pins['4.48G-live-zoom'], 'Unexpected 4.48G candidate'

native = REPO / 'patches/native448h'
native_pins = json.loads((native / 'source-fingerprints.json').read_text())
assert native_pins['4.48G-live-zoom'] == live_pins['4.48G-live-zoom'], 'Unexpected 4.48G base'
apply_exposure_stage(candidate, dest / 'verification', native.name, '4.48H-native-preview', '4.48G-live-zoom')
assert fingerprint(inventory(candidate)) == native_pins['4.48H-native-preview'], 'Unexpected 4.48H candidate'

# Collect the verified H input digests for computing the new stage pins locally.
# Include only relative paths and SHA-256s, no application sources or binaries.
import base64
import hashlib
import zlib

baseline = inventory(candidate)
assert fingerprint(baseline) == native_pins['4.48H-native-preview']
encoded = base64.b64encode(zlib.compress(json.dumps(baseline, sort_keys=True).encode(), 9)).decode()
print('::group::Verified 4.48H input inventory for 4.48I')
for offset in range(0, len(encoded), 3500):
    print('H_INPUT', offset, encoded[offset:offset + 3500])
print('::endgroup::')
gradle = (candidate / 'app/build.gradle').read_bytes()
for src, dst in ((b'versionCode 27458', b'versionCode 27459'),
                 (b'4.48H-native-preview', b'4.48I-independent-zoom'),
                 (b'M9Cam_4.48H_NativePreview-', b'M9Cam_4.48I_IndependentZoom-')):
    assert gradle.count(src) == 1
    gradle = gradle.replace(src, dst)
print('I_GRADLE_SHA256', hashlib.sha256(gradle).hexdigest())
