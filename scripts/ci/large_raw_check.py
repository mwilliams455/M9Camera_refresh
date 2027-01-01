#!/usr/bin/env python3
"""LARGERAW382: keep every renderer ready for the 50 MP RAW stream.

Checks a reconstructed source tree (python3 scripts/ci/large_raw_check.py SOURCE_TREE) against
the checklist in docs/large-raw-renderers.md (rule numbers as there), so a new renderer, or a
change to an existing one, cannot quietly bring back what stops a 50 MP photograph:

Rule 1, size limits. A check that throws or returns when a width, height or long side exceeds a
   constant from 1024 to 8191, or a pixel count exceeds one from 4 million to just under the
   50 MP readout (8192 x 6144), turns a 50 MP frame away. Only the listed limits may stay.
   Limits that only scale or clamp (such as the exposure meter's 1600-pixel image) are fine.
Rule 2, direct buffers. On Android, ByteBuffer.allocateDirect is backed by the app's Java heap
   (about 512 MB in all), and one 50 MP RGB16 plane is 300 MB. Each file may allocate direct
   buffers only as often as the allowlist below says, and only for the reason given there.
   Whole-frame working memory belongs in native memory (M9NativeFrameBuffer) instead.
Rule 5, native frame buffers. Every M9NativeFrameBuffer that is allocated is held in a named
   local and closed in the same file, so its memory is returned when the render ends.
Rule 6, capture budget. Every photograph queue (a class named ...SaveQueue or ...RenderQueue)
   reads RawCaptureBudget, and the camera sets that budget from the RAW reader it configures.
Rule 9, RAW origin. A file that turns a photograph away because it cannot place the RAW on the
   sensor (a thrown message about the "sensor origin") finds the origin with
   RawReadoutOrigin.resolve, which also accepts the full unbinned readout of a sensor that
   describes itself at its binned size (8192 x 6144 from a camera reporting 4096 x 3072).
Rule 11, DNG lens-shading area. A file that writes a DNG's lens-shading map (setGainMap) takes
   the map's area from DngGainMapArea.of, so the 50 MP readout of a sensor described at
   4096 x 3072 is corrected across the whole frame, not only its top-left quarter.
Rule 12, delivered sensitivity. A file that normalises a photograph's RAW (normalizeRaw... or
   normalizeBayer...) takes the white level it normalises with from RawSensitivityPush, so a
   frame that received less sensitivity than it asked for (the 50 MP stream delivers about
   ISO 800 when asked for ISO 2500) is rendered at the exposure it asked for, not dark.

Prints each rule's result and exits non-zero on any violation. Changing an allowlist is a review
decision: say in the commit why the new entry cannot reach a 50 MP frame.
"""
import contextlib
import io
import re
import sys
from pathlib import Path

JAVA_ROOT = Path('app/src/main/java/com/particlesdevs/photoncamera')
NATIVE_ROOT = Path('app/src/main/cpp')

# 50 MP full-resolution readout: 8192 x 6144 sites.
READOUT_LONG_SIDE = 8192
READOUT_SITES = 8192 * 6144

# Rule 2: files that may call ByteBuffer.allocateDirect, how many times, and why none of those
# buffers is a whole RAW frame of a still photograph. Paths are relative to JAVA_ROOT.
DIRECT_BUFFERS = {
    'util/BufferUtils.java': (1, 'float arrays for OpenGL uniforms and vertices'),
    'ui/camera/views/viewfinder/MainRenderer.java': (5, 'viewfinder geometry and preview-sized textures'),
    'ui/camera/views/viewfinder/MonoRenderer.java': (7, 'viewfinder geometry and preview-sized textures'),
    'ui/camera/views/viewfinder/M10RViewfinder.java': (4, 'viewfinder geometry and preview-sized textures'),
    'm10r/M10RPreviewGl1A.java': (2, 'live preview OpenGL geometry'),
    'm10r/M10RMeterArea1A.java': (1, 'fixed 128 x 176 meter-area thumbnail'),
    'processing/opengl/GLTexture.java': (1, 'Photon OpenGL pipeline, not used by M9, Monochrom or M10-R stills'),
    'processing/opengl/GLProg.java': (2, 'Photon OpenGL program uniforms'),
    'processing/opengl/GLBuffer.java': (1, 'Photon OpenGL pipeline buffers'),
    'processing/opengl/GLCoreBlockProcessing.java': (2, 'Photon OpenGL pipeline readback'),
    'processing/opengl/GLImage.java': (2, 'Photon OpenGL pipeline images'),
    'processing/opengl/preview/MainRenderer.java': (2, 'preview OpenGL geometry'),
    'processing/opengl/GLSquareModel.java': (1, 'OpenGL quad geometry'),
    'processing/M9DngNoiseStage.java': (1, 'filtered DNG plane, 2 bytes per site; the filter runs only '
                                           'up to 32 MP (rule 1), so never for the 50 MP readout'),
    'processing/processor/RawVideoProcessor.java': (2, 'RAW video only; the M9 app does not record video'),
    'processing/ml/FlowNetNcnnProcessor.java': (2, 'Photon ML model tensors'),
    'processing/StripJpeg487.java': (1, '64 rows of the finished picture per JPEG thread: 2 MB each, up to 6 threads'),
    'm9/preview/M9LivePreview1A.java': (1, 'M9 live RAW preview, switched off (M9LivePreview1A.ENABLED)'),
}

# Rule 1: size limits below the 50 MP readout that may stay, as (path, text on the line, why).
SIZE_LIMITS = [
    ('capture/StillRawResolution.java', 'if (sites >= 11_500_000 && sites < 14_000_000) return "12.5M";',
     'UI label for the standard band; a measured 50 MP frame has already returned its 50M label'),
    ('m10r/PerspectiveDngFile.java', 'width > 1440', 'DNG review thumbnail, not the RAW'),
    ('m10r/PerspectiveDngFile.java', 'height > 1440', 'DNG review thumbnail, not the RAW'),
    ('processing/M9DngNoiseStage.java', '32_000_000L',
     'DNG noise filter stays off above 32 MP until it is checked on a 50 MP device readout'),
    ('m9dngnoise/raw16_adapter.cpp', '32000000', 'the same DNG noise filter limit, in native code'),
]

# Rule 6: queues that hold photographs but are not on a save path, and why.
QUEUES_WITHOUT_BUDGET = {
    'monochrom/render/M9PrimaryRenderQueue.java':
        'not on a save path: DefaultSaver sends Monochrom photographs to MonoSaveQueue',
}

SIDE = r'(?:\b\w*(?:[Ww]idth|[Hh]eight|[Ss]ide)\b|\b[wWhH]\b|Math\.max\([^()]*\))'
SIDE_LIMIT = re.compile(SIDE + r'\s*>=?\s*(\d+|[A-Z][A-Z0-9_]*)\b')
SIDE_LIMIT_FLIPPED = re.compile(r'\b(\d+|[A-Z][A-Z0-9_]*)\s*<=?\s*' + SIDE)
COUNT_LIMIT = re.compile(r'[\w)\]]\s*>=?\s*(\d[\d_]*)[uUlL]*\b')
CONSTANT = re.compile(r'\bstatic\s+final\s+(?:int|long)\s+([A-Z][A-Z0-9_]*)\s*=\s*([\d_]+)L?\s*;')


def strip_comments(text):
    """Blank out comments and string literals, keeping line numbers."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith('//', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            out.append(' ' * (j - i)); i = j
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r'[^\n]', ' ', text[i:j])); i = j
        elif c in '"\'':
            j = i + 1
            while j < n and text[j] != c and text[j] != '\n':
                j += 2 if text[j] == '\\' else 1
            out.append(c + ' ' * (min(j, n) - i - 1) + (c if j < n else '')); i = j + 1
        else:
            out.append(c); i += 1
    return ''.join(out)


def number(token):
    return int(token.replace('_', ''))


def check_direct_buffers(tree, problems):
    counts = {}
    for path in sorted((tree / JAVA_ROOT).rglob('*.java')):
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        n = len(re.findall(r'\ballocateDirect\s*\(', code))
        if n:
            counts[path.relative_to(tree / JAVA_ROOT).as_posix()] = n
    for rel, n in counts.items():
        allowed = DIRECT_BUFFERS.get(rel, (0, None))[0]
        if n > allowed:
            problems.append(f'rule 2: {rel} allocates direct buffers {n} time(s), {allowed} allowed. '
                            'A whole-frame buffer belongs in M9NativeFrameBuffer; a small one needs an '
                            'allowlist entry in scripts/ci/large_raw_check.py saying why it is small.')
    for rel, (allowed, _) in DIRECT_BUFFERS.items():
        if counts.get(rel, 0) < allowed:
            print(f'rule 2: note: {rel} now allocates {counts.get(rel, 0)} direct buffer(s), '
                  f'allowlist says {allowed}; the entry can be reduced')
    print(f'rule 2: {sum(counts.values())} direct-buffer allocations in {len(counts)} files checked')


def allowed_limit(rel, line):
    return any(rel == p and text in line for p, text, _ in SIZE_LIMITS)


def rejects(code, end):
    """Whether the limit ending at offset end turns the frame away: the statement it guards,
    up to the next semicolon, throws or returns. A limit that only scales or clamps is fine."""
    stop = code.find(';', end)
    return re.search(r'\b(throw|return)\b', code[end:stop if stop >= 0 else len(code)]) is not None


def check_size_limits(tree, problems):
    checked = 0
    sources = [(p, JAVA_ROOT) for p in (tree / JAVA_ROOT).rglob('*.java')]
    sources += [(p, NATIVE_ROOT) for ext in ('*.cpp', '*.cc', '*.h', '*.hpp', '*.inc')
                for p in (tree / NATIVE_ROOT).rglob(ext)]
    for path, root in sorted(sources):
        rel = path.relative_to(tree / root).as_posix()
        if '/upstream/' in '/' + rel:
            continue
        raw = path.read_text(encoding='utf-8', errors='replace')
        code = strip_comments(raw)
        constants = {m.group(1): number(m.group(2)) for m in CONSTANT.finditer(code)}
        raw_lines = raw.splitlines()
        checked += 1
        found = {}
        for m in list(SIDE_LIMIT.finditer(code)) + list(SIDE_LIMIT_FLIPPED.finditer(code)):
            token = m.group(1)
            value = number(token) if token[0].isdigit() else constants.get(token)
            if value is not None and 1024 <= value < READOUT_LONG_SIDE and rejects(code, m.end()):
                found.setdefault(code.count('\n', 0, m.start()) + 1, []).append(
                    f'side limit {" ".join(m.group(0).split())} ({value})')
        for m in COUNT_LIMIT.finditer(code):
            value = number(m.group(1))
            if 4_000_000 <= value < READOUT_SITES and rejects(code, m.end()):
                found.setdefault(code.count('\n', 0, m.start()) + 1, []).append(
                    f'pixel-count limit {" ".join(m.group(0).split())}')
        for lineno, what in sorted(found.items()):
            if not allowed_limit(rel, raw_lines[lineno - 1]):
                problems.append(f'rule 1: {rel}:{lineno}: {"; ".join(what)} would turn the 50 MP '
                                f'readout ({READOUT_LONG_SIDE} long side, {READOUT_SITES} sites) away')
    print(f'rule 1: {checked} source files checked for size limits below the 50 MP readout')


def check_capture_budget(tree, problems):
    java = tree / JAVA_ROOT
    queues = sorted(p for p in java.rglob('*.java') if re.search(r'(SaveQueue|RenderQueue)\.java$', p.name))
    for path in queues:
        rel = path.relative_to(java).as_posix()
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        if 'RawCaptureBudget' in code:
            continue
        if rel in QUEUES_WITHOUT_BUDGET:
            if re.search(r'\benqueue\s*\(', code):
                callers = [p.relative_to(java).as_posix() for p in java.rglob('*.java') if p != path
                           and re.search(re.escape(rel[:-5].replace('/', '.')) + r'\.enqueue\s*\(',
                                         strip_comments(p.read_text(encoding='utf-8', errors='replace')))]
                if callers:
                    problems.append(f'rule 6: {rel} is listed as off the save path but {", ".join(callers)} '
                                    'enqueue photographs through it; it must read RawCaptureBudget')
            continue
        problems.append(f'rule 6: {rel} holds photographs but does not read RawCaptureBudget, so a '
                        '50 MP stream would keep the 12.5 MP queue depth')
    controller = java / 'capture/CaptureController.java'
    code = strip_comments(controller.read_text(encoding='utf-8', errors='replace'))
    # From 5.49 RawReader549 creates it, the same way on every phone.
    reader = re.search(r'\bmImageReaderRaw = (?:ImageReader\.newInstance|RawReader549\.open)\b', code)
    configure = code.find('RawCaptureBudget.configure(')
    if reader is None or configure < reader.start():
        problems.append('rule 6: CaptureController must call RawCaptureBudget.configure after creating '
                        'the RAW reader, so queues see the stream actually configured')
    print(f'rule 6: {len(queues)} photograph queues checked')


def check_native_frame_buffers(tree, problems):
    java = tree / JAVA_ROOT
    allocations = 0
    for path in sorted(java.rglob('*.java')):
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        for m in re.finditer(r'\bM9NativeFrameBuffer\s+(\w+)\s*=[^;]*\bM9NativeFrameBuffer\.allocate\s*\(', code):
            allocations += 1
            name = m.group(1)
            if not re.search(r'\b' + re.escape(name) + r'\s*\.\s*close\s*\(\s*\)', code) and not re.search(
                    r'try\s*\([^)]*\b' + re.escape(name) + r'\b', code):
                rel = path.relative_to(java).as_posix()
                problems.append(f'rule 5: {rel}: native frame buffer {name} is never closed')
        named = len(re.findall(r'\bM9NativeFrameBuffer\s+\w+\s*=[^;]*\bM9NativeFrameBuffer\.allocate\s*\(', code))
        if len(re.findall(r'\bM9NativeFrameBuffer\.allocate\s*\(', code)) > named:
            rel = path.relative_to(java).as_posix()
            problems.append(f'rule 5: {rel}: allocate a native frame buffer into a named local '
                            '(M9NativeFrameBuffer name = M9NativeFrameBuffer.allocate(...)) and close it')
    print(f'rule 5: {allocations} native frame buffer allocations checked')


ORIGIN_REFUSAL = re.compile(r'throw\s+new\s+\w+\s*\(\s*"[^"]*sensor origin', re.IGNORECASE)
ORIGIN_RESOLVER = 'processing/RawReadoutOrigin.java'


def check_raw_origin(tree, problems):
    java = tree / JAVA_ROOT
    found = 0
    for path in sorted(java.rglob('*.java')):
        rel = path.relative_to(java).as_posix()
        if rel == ORIGIN_RESOLVER:
            continue
        raw = path.read_text(encoding='utf-8', errors='replace')
        if not ORIGIN_REFUSAL.search(raw):
            continue
        found += 1
        if not re.search(r'\bRawReadoutOrigin\s*\.\s*resolve\s*\(', strip_comments(raw)):
            problems.append(f'rule 9: {rel} turns a photograph away when it cannot place the RAW on the '
                            'sensor, but does not find the origin with RawReadoutOrigin.resolve, so the '
                            '50 MP unbinned readout of a sensor described at 4096 x 3072 would fail')
    print(f'rule 9: {found} RAW origin checks found')


GAIN_MAP_CALL = re.compile(r'\bsetGainMap\s*\(')


def check_gain_map_area(tree, problems):
    java = tree / JAVA_ROOT
    found = 0
    for path in sorted(java.rglob('*.java')):
        rel = path.relative_to(java).as_posix()
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        calls = [m for m in GAIN_MAP_CALL.finditer(code)
                 if not re.search(r'\bvoid\s+$', code[max(0, m.start() - 40):m.start()])]
        if not calls:
            continue
        found += 1
        if not re.search(r'\bDngGainMapArea\s*\.\s*of\s*\(', code):
            problems.append(f'rule 11: {rel} writes a DNG lens-shading map without taking its area from '
                            'DngGainMapArea.of, so a 50 MP DNG from a sensor described at 4096 x 3072 '
                            'would be corrected only in its top-left quarter')
    print(f'rule 11: {found} DNG lens-shading writers checked')


NORMALISE_CALL = re.compile(r'\bnormali[sz]e(?:Raw|Bayer)\w*\s*\(')


def check_sensitivity_push(tree, problems):
    java = tree / JAVA_ROOT
    found = 0
    for path in sorted(java.rglob('*.java')):
        rel = path.relative_to(java).as_posix()
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        # A call, not a declaration: no return type directly before the name.
        calls = [m for m in NORMALISE_CALL.finditer(code)
                 if not re.search(r'(?<![\w.])(?!return\b)[A-Za-z_][\w<>\[\]]*\s+$',
                                  code[max(0, m.start() - 60):m.start()])]
        if not calls:
            continue
        found += 1
        if not (re.search(r'\bRawSensitivityPush\b', code) and re.search(r'\.\s*whiteLevel\s*\(', code)):
            problems.append(f'rule 12: {rel} normalises a photograph\'s RAW without taking its white level '
                            'from RawSensitivityPush, so a frame that received less sensitivity than it '
                            'asked for (the 50 MP stream delivers about ISO 800) would render dark')
    print(f'rule 12: {found} RAW normalisers checked')
    # ISOTAG391: a DNG that opens at the pushed exposure reports the ISO the JPEG reports.
    writers = 0
    for path in sorted(java.rglob('*.java')):
        rel = path.relative_to(java).as_posix()
        code = strip_comments(path.read_text(encoding='utf-8', errors='replace'))
        if not re.search(r'\.\s*baselineExposureEv\s*\(', code):
            continue
        writers += 1
        if not re.search(r'\.\s*recordedIso\s*\(', code):
            problems.append(f'rule 12: {rel} adds the push to a DNG\'s BaselineExposure without recording '
                            'RawSensitivityPush.recordedIso as its ISO, so the DNG would report the ISO the '
                            'sensor delivered (ISO 800) while the JPEG reports the ISO it was taken for')
    print(f'rule 12: {writers} pushed DNG writers checked')


def run(tree):
    problems = []
    check_size_limits(tree, problems)
    check_direct_buffers(tree, problems)
    check_native_frame_buffers(tree, problems)
    check_capture_budget(tree, problems)
    check_raw_origin(tree, problems)
    check_gain_map_area(tree, problems)
    check_sensitivity_push(tree, problems)
    return problems


SELF_TEST_BASE = {
    'capture/CaptureController.java': (
        'class CaptureController { void reader() {\n'
        '    mImageReaderRaw = ImageReader.newInstance(w, h, f, 3);\n'
        '    RawCaptureBudget.configure(w, h);\n} }\n'),
    'q9/render/Q9SaveQueue.java': 'class Q9SaveQueue { int n() { return RawCaptureBudget.maxInFlight(); } }\n',
    'q9/render/Q9Origin.java': (
        'class Q9Origin { Object o(CameraCharacteristics c, int w, int h) {\n'
        '    RawReadoutOrigin origin = RawReadoutOrigin.resolve(c, w, h);\n'
        '    if (origin == null) throw new IllegalStateException(\n'
        '            "Q9 cannot prove RAW sensor origin for " + w + "x" + h);\n'
        '    return origin;\n} }\n'),
    'q9/render/Q9Dng.java': (
        'class Q9Dng { void d(DngCreator c, Parameters p) {\n'
        '    int[] a = DngGainMapArea.of(p.sensorPix.left, p.sensorPix.top, p.sensorPix.right,\n'
        '            p.sensorPix.bottom, p.rawSize.x, p.rawSize.y, p.isCropped);\n'
        '    c.setGainMap(p.gainMap, a[0], a[1], a[2], a[3], p.mapSize.x, p.mapSize.y);\n} }\n'),
    'q9/render/Q9Normalise.java': (
        'class Q9Normalise { static native long normalizeRawDirect(ByteBuffer b, int white);\n'
        '  long n(ByteBuffer b, int white, float[] black, RawSensitivityPush push) {\n'
        '    return normalizeRawDirect(b, push.whiteLevel(white, black)); } }\n'),
    'q9/render/Q9DngIso.java': (
        'class Q9DngIso { void d(DngCreator c, Parameters p, RawSensitivityPush push) {\n'
        '    if (push.applied()) { c.setBaselineExposure(push.baselineExposureEv());\n'
        '        c.setIso((short) push.recordedIso(p.iso)); } } }\n'),
    'q9/render/Q9Renderer.java': (
        'class Q9Renderer {\n'
        '  // ByteBuffer.allocateDirect(width * height * 6) used to live here.\n'
        '  static final int METER_LONG_SIDE = 1600;\n'
        '  void render(int width, int height) {\n'
        '    if (Math.max(width, height) > MAX_RAW_LONG_SIDE) throw new IllegalArgumentException("size");\n'
        '    if (Math.max(width, height) > METER_LONG_SIDE) {\n'
        '        double sc = METER_LONG_SIDE / (double) Math.max(width, height);\n'
        '    }\n'
        '    final M9NativeFrameBuffer plane = M9NativeFrameBuffer.allocate(6L * width * height);\n'
        '    try { work(plane.buffer()); } finally { plane.close(); }\n'
        '  }\n}\n'),
}

# Each mutation must fail with the given rule: a file written under JAVA_ROOT (or NATIVE_ROOT for
# native:), or None to strip CaptureController of its budget call.
SELF_TEST_MUTANTS = [
    ('rule 2', 'q9/render/Q9Frame.java',
     'class Q9Frame { ByteBuffer f(int w, int h) { return ByteBuffer.allocateDirect(w * h * 6); } }\n'),
    ('rule 1', 'q9/render/Q9Guard.java',
     'class Q9Guard { void g(int width, int height) {\n'
     '  if (Math.max(width, height) > 4096) throw new IllegalArgumentException("too big"); } }\n'),
    ('rule 1', 'q9/render/Q9Named.java',
     'class Q9Named { static final int LONG_SIDE = 4096;\n void g(int w, int h) {\n'
     '  if (Math.max(w, h) > LONG_SIDE) {\n    throw new IllegalArgumentException("too big");\n  } } }\n'),
    ('rule 1', 'q9/render/Q9Count.java',
     'class Q9Count { Object g(int w, int h) { if ((long) w * h > 20_000_000L) return null; return this; } }\n'),
    ('rule 1', 'native:q9/q9_native.cpp',
     'int q9(int width, int height) {\n  if (width>4096 || height>4096) return -1;\n  return 0;\n}\n'),
    ('rule 6', 'q9/render/Q9RenderQueue.java', 'class Q9RenderQueue { static final int MAX = 3; }\n'),
    ('rule 6', 'capture/CaptureController.java', None),
    ('rule 6', 'capture/CaptureController.java',
     'class CaptureController { void reader() {\n    RawCaptureBudget.configure(w, h);\n'
     '    mImageReaderRaw = RawReader549.open(s, f, 3, false);\n} }\n'),
    ('rule 6', 'capture/CaptureController.java',
     'class CaptureController { void reader() {\n    mImageReaderRaw = RawReader549.open(s, f, 3, false);\n} }\n'),
    ('rule 5', 'q9/render/Q9Leak.java',
     'class Q9Leak { void r(long n) { M9NativeFrameBuffer leaked = M9NativeFrameBuffer.allocate(n); } }\n'),
    ('rule 9', 'q9/render/Q9Origin.java',
     'class Q9Origin { int[] o(Size pixel, int w, int h) {\n'
     '  // RawReadoutOrigin.resolve(c, w, h) is only mentioned in this comment.\n'
     '  if (w == pixel.getWidth() && h == pixel.getHeight()) return new int[]{0, 0};\n'
     '  throw new IllegalStateException("Q9 cannot prove RAW sensor origin for " + w + "x" + h); } }\n'),
    ('rule 11', 'q9/render/Q9Dng.java',
     'class Q9Dng { void d(DngCreator c, Parameters p) {\n'
     '  // DngGainMapArea.of(...) is only mentioned in this comment.\n'
     '  c.setGainMap(p.gainMap, p.sensorPix.left, p.sensorPix.top, p.sensorPix.right,\n'
     '      p.sensorPix.bottom, p.mapSize.x, p.mapSize.y); } }\n'),
    ('rule 12', 'q9/render/Q9Normalise.java',
     'class Q9Normalise { static native long normalizeRawDirect(ByteBuffer b, int white);\n'
     '  // RawSensitivityPush.whiteLevel(white, black) is only mentioned in this comment.\n'
     '  long n(ByteBuffer b, int white) { return normalizeRawDirect(b, white); } }\n'),
    ('rule 12', 'q9/render/Q9DngIso.java',
     'class Q9DngIso { void d(DngCreator c, Parameters p, RawSensitivityPush push) {\n'
     '  // push.recordedIso(p.iso) is only mentioned in this comment.\n'
     '  if (push.applied()) c.setBaselineExposure(push.baselineExposureEv()); } }\n'),
]


def self_test():
    import tempfile
    failures = []
    for label, path, text in [('base', None, None)] + SELF_TEST_MUTANTS:
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            java = tree / JAVA_ROOT
            (tree / NATIVE_ROOT).mkdir(parents=True)
            for rel, body in SELF_TEST_BASE.items():
                (java / rel).parent.mkdir(parents=True, exist_ok=True)
                (java / rel).write_text(body)
            if path is not None:
                target = tree / NATIVE_ROOT / path[7:] if path.startswith('native:') else java / path
                if text is None:
                    target.write_text('class CaptureController { }\n')
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text)
            with contextlib.redirect_stdout(io.StringIO()):
                problems = run(tree)
            if label == 'base':
                ok = not problems
            else:
                ok = any(p.startswith(label + ':') for p in problems)
            print(f'self-test {label:6} {path or "(base tree)"}: {"ok" if ok else "WRONG"}')
            if not ok:
                failures.append(f'{label} {path}: {problems}')
    if failures:
        sys.exit('large-RAW check self-test failed:\n' + '\n'.join(failures))
    print('LARGERAW382 large-RAW check self-test passed')


def main():
    if sys.argv[1:] == ['--self-test']:
        self_test()
        return
    if len(sys.argv) != 2:
        sys.exit('usage: large_raw_check.py SOURCE_TREE | --self-test')
    tree = Path(sys.argv[1]).resolve()
    if not (tree / JAVA_ROOT).is_dir():
        sys.exit(f'{tree} is not an M9Cam source tree')
    problems = run(tree)
    if problems:
        print('\nLARGERAW382 large-RAW check failed (docs/large-raw-renderers.md):')
        for p in problems:
            print(' - ' + p)
        sys.exit(1)
    print('LARGERAW382 large-RAW check passed')


if __name__ == '__main__':
    main()
