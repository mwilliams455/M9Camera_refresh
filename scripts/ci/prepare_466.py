"""M9 Auto three-way comparison, independently checked against the pinned 4.65 inventory."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import inventory, fingerprint

VERSION = '4.66-m9-comparison'
PARENT = '4.65-m10r-auto-calibration'
STAGE = REPO / 'patches/m9compare466'
BASE = 'app/src/main/java/com/particlesdevs/photoncamera/'
PARAMS = BASE + 'processing/render/M9CaptureParameters.java'
QUEUE = BASE + 'm9/render/M9PrimaryRenderQueue.java'
GRADLE = 'app/build.gradle'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def revise(name, data):
    # The edits are deliberately literal. Never dispatch by a line number or phone name.
    if name == GRADLE:
        edits = [
            ('versionCode 27478', 'versionCode 27479'),
            ("versionName '4.65-m10r-auto-calibration'", "versionName '4.66-m9-comparison'"),
            ('M9Cam_4.65_M10RAutoCalibration-', 'M9Cam_4.66_M9Compare-'),
        ]
    elif name == PARAMS:
        edits = [('''        return capture == null ? M9WhiteBalance.AUTO : capture.wb;''',
                  '''        return capture == null ? M9WhiteBalance.AUTO
                : com.particlesdevs.photoncamera.m9.render.M9Compare466.whiteOr(capture.wb);
    }

    /** Use the capture's original controls. No fresh preference or camera reads. */
    public com.particlesdevs.photoncamera.m9.render.M9Compare466 comparison466(
            com.particlesdevs.photoncamera.processing.ImageFrame frame,
            android.hardware.camera2.CaptureResult result) {
        if (wb.mode != M9WhiteBalance.Mode.AUTO) return null;
        return com.particlesdevs.photoncamera.m9.render.M9Compare466.plan(
                frame, characteristics, result, cfaPattern, dynamicBlack, blackOverride,
                dynamicWhite, whiteOverride);''')]
    elif name == QUEUE:
        edits = [('''                renderResult = M9R35Renderer.renderAndSavePrimary(
                        dngPath, ownedFrame, characteristics, captureResult, captureRequest, cameraRotation, saturationBank, contrastLevel, sharpnessLevel, tungstenGuardEnabled, falloffStrength, output.jpeg, true);''',
                  '''                // The queue still owns the one ImageFrame until all encodes have returned.
                final M9Compare466 comparison466 = output.jpeg
                        ? captureParameters.comparison466(ownedFrame, captureResult) : null;
                final Path first466 = comparison466 == null ? dngPath : M9Compare466.name(dngPath, "A_Current");
                renderResult = M9R35Renderer.renderAndSavePrimary(
                        first466, ownedFrame, characteristics, captureResult, captureRequest, cameraRotation,
                        saturationBank, contrastLevel, sharpnessLevel, tungstenGuardEnabled, falloffStrength,
                        output.jpeg, true);
                if (comparison466 != null) {
                    comparison466.extras(dngPath, renderResult, processingEventsListener, target466 ->
                            M9R35Renderer.renderAndSavePrimary(target466, ownedFrame, characteristics,
                                    captureResult, captureRequest, cameraRotation, saturationBank,
                                    contrastLevel, sharpnessLevel, tungstenGuardEnabled, falloffStrength,
                                    true, true));
                }''')]
    else:
        raise ValueError('Unexpected input ' + name)
    for old, new in edits:
        if data.count(old.encode()) != 1 or new.encode() in data:
            raise ValueError('Unexpected parent content in ' + name)
        data = data.replace(old.encode(), new.encode())
    return data


def prepare(dest):
    subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_465.py', dest], check=True)
    src = dest / 'PhotonCamera_465'
    target = dest / 'PhotonCamera_466'
    reports = dest / 'verification'
    pins = json.loads((STAGE / 'source-fingerprints.json').read_text())
    hashes = json.loads((STAGE / 'source-hashes.json').read_text())
    before = inventory(src)
    if fingerprint(before) != pins[PARENT]:
        raise ValueError('4.65 parent changed')
    checks = pins[VERSION]
    if (fingerprint(hashes) != checks['javaChangeSha256']
            or sha((STAGE / 'source.patch').read_bytes()) != checks['patchSha256']
            or sha(Path(__file__).read_bytes()) != checks['prepareSha256']):
        raise ValueError('Unrecognised 4.66 change set')
    expected = dict(before)
    for path, pair in hashes.items():
        if before.get(path) != pair['before'] or not path.endswith('.java'):
            raise ValueError('Unexpected Java file ' + path)
        expected[path] = pair['after']
    shutil.copytree(src, target, ignore=shutil.ignore_patterns('.git'))
    apply_exposure_stage(target, reports, STAGE.name, VERSION, PARENT)
    resolved = {}
    for name in (PARAMS, QUEUE, GRADLE):
        data = (src / name).read_bytes()
        if sha(data) != checks['parents'][name] or name in hashes:
            raise ValueError('Unexpected source ' + name)
        revised = revise(name, data)
        expected[name] = sha(revised)
        (target / name).write_bytes(revised)
        resolved[name] = {'before': sha(data), 'after': expected[name]}
    if inventory(target) != expected:
        raise ValueError('Unexpected 4.66 candidate inventory')
    p = reports / (STAGE.name + '.json')
    report = json.loads(p.read_text())
    report.update(resolvedChanges=resolved, changedFiles=sorted([*hashes, *resolved]),
                  scopedSha256=fingerprint(expected), parentScopedSha256=pins[PARENT])
    p.write_text(json.dumps(report, indent=2) + '\n')
    print('Verified 4.66 candidate', report['scopedSha256'])


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve())
