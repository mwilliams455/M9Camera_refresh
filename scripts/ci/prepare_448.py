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

independent = REPO / 'patches/independent448i'
independent_pins = json.loads((independent / 'source-fingerprints.json').read_text())
assert independent_pins['4.48H-native-preview'] == native_pins['4.48H-native-preview'], 'Unexpected 4.48H base'
apply_exposure_stage(candidate, dest / 'verification', independent.name, '4.48I-independent-zoom', '4.48H-native-preview')
assert fingerprint(inventory(candidate)) == independent_pins['4.48I-independent-zoom'], 'Unexpected 4.48I candidate'

sweep = REPO / 'patches/sweep448j'
sweep_pins = json.loads((sweep / 'source-fingerprints.json').read_text())
assert sweep_pins['4.48I-independent-zoom'] == independent_pins['4.48I-independent-zoom'], 'Unexpected 4.48I base'
apply_exposure_stage(candidate, dest / 'verification', sweep.name, '4.48J-zoom-sweep', '4.48I-independent-zoom')
assert fingerprint(inventory(candidate)) == sweep_pins['4.48J-zoom-sweep'], 'Unexpected 4.48J candidate'

continuity = REPO / 'patches/continuity448k'
continuity_pins = json.loads((continuity / 'source-fingerprints.json').read_text())
assert continuity_pins['4.48J-zoom-sweep'] == sweep_pins['4.48J-zoom-sweep'], 'Unexpected 4.48J base'
apply_exposure_stage(candidate, dest / 'verification', continuity.name, '4.48K-zoom-continuity', '4.48J-zoom-sweep')
assert fingerprint(inventory(candidate)) == continuity_pins['4.48K-zoom-continuity'], 'Unexpected 4.48K candidate'

# Compare the reconstructed public host code with the 3.73 M10-R import before connecting AWB.
# Include only the listed versioned Java inputs from the verified tree, before Gradle runs.
if __name__ == '__main__':
    import hashlib
    root = candidate / 'app/src/main/java/com/particlesdevs/photoncamera'
    out = REPO / 'ci-reports/golden/awb-parent'
    paths = (
        'capture/CaptureController.java', 'capture/RawGeometry1A.java',
        'processing/ImageFrame.java', 'processing/RAW16Saver.java',
        'processing/DefaultSaver.java', 'processing/ImageSaver.java',
        'processing/SaverImplementation.java', 'renderprofile/ProfileCapture.java',
        'm9/render/M9PhysicalCaptureResult1A.java', 'm9/render/M10RSaveJob.java',
        'm9/preview/M9LampWhiteProbe419.java', 'm10r/M10RHostPreview.java',
        'm10r/M10RNativeRenderer.java', 'm10r/M10RPreviewState1A.java',
        'm10r/M10RPreviewGl1A.java', 'm10r/M10RExposureNative1B.java',
        'm10r/M10RPreviewContinuity1C.java', 'ui/camera/views/viewfinder/M10RViewfinder.java',
        'm10r/M10RDrive.java', 'm10r/M10RExposureRaw1E.java',
    )
    for name in paths:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, out / name)
    projected = (candidate/'app/build.gradle').read_text()
    for old,new in [('versionCode 27461','versionCode 27462'),
                    ('4.48K-zoom-continuity','4.49-m10r-auto-wb'),
                    ('M9Cam_4.48K_ZoomContinuity-', 'M9Cam_4.49_M10RAutoWB-')]:
        assert projected.count(old) == 1
        projected = projected.replace(old,new)
    sha = hashlib.sha256(projected.encode()).hexdigest()
    print('M10R AWB 449 prospective Gradle SHA-256', sha, flush=True)
    (out/'gradle.sha256').write_text(sha + '\n')
