package com.particlesdevs.photoncamera.golden;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assume.assumeTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import android.app.Application;
import android.graphics.Bitmap;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.params.RggbChannelVector;
import android.media.Image;
import android.util.Rational;

import com.particlesdevs.photoncamera.app.PhotonCamera;
import com.particlesdevs.photoncamera.m10r.M10RNativeRenderer;
import com.particlesdevs.photoncamera.m10r.M10RRawBinding4A;
import com.particlesdevs.photoncamera.m10r.M10RRawCapabilities4A;
import com.particlesdevs.photoncamera.m10r.M10RSaturation;
import com.particlesdevs.photoncamera.processing.ImageFrame;
import com.particlesdevs.photoncamera.renderprofile.ProfileCapture;
import com.particlesdevs.photoncamera.renderprofile.RenderProfile;
import com.particlesdevs.photoncamera.settings.PreferenceKeys;
import com.particlesdevs.photoncamera.settings.SettingsManager;
import com.particlesdevs.photoncamera.util.AssetLoader;

import org.json.JSONObject;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;

import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import java.util.TreeSet;

/**
 * M10RGOLDENRENDER410: golden-image check for the M10-R look, end to end.
 *
 * <p>Deterministic synthetic RAW frames go through {@link M10RNativeRenderer#render}, the call the
 * capture path makes when it saves an M10-R photo, with the real M10-R native libraries and OpenCV
 * built for the host. That covers every step of the M10-R photo, in order: the white balance it
 * chooses from the RAW, the colour matrices it builds from the camera's calibration, RAW
 * reconstruction, the tone, contrast and saturation tables, detail, and orientation. The SHA-256 of
 * every output pixel is compared with pinned values, so any change to how the M10-R renders shows
 * up bit for bit.
 *
 * <p>The scenes and the camera calibration are the M9 golden check's (M9GoldenRenderTest), so both
 * checks describe the same phone. The M10-R also needs the capture's RAW binding: the frame is
 * bound to a direct (non-logical) camera whose image, result and request agree, as on the phone, so
 * the white balance takes the same-frame path a real photo takes. One case leaves the frame unbound
 * and one asks for manual white balance, to pin the other two paths.
 *
 * <p>Runs only when {@code M10R_GOLDEN_NATIVES} names a directory that is also on
 * {@code LD_LIBRARY_PATH} with the M10-R libraries and libopencv_java4.so
 * (scripts/ci/golden/build_m10r_natives.sh). {@code M10R_GOLDEN_EXPECTED} is the pinned JSON to
 * compare with; {@code M10R_GOLDEN_RECORD} is where to write what this run produced, and
 * {@code M9_GOLDEN_PREVIEW} a directory for small previews.
 *
 * <p>A second check renders a grid of 64,000 colours through the contexts the exposure meter and the
 * live view build (exposureContext1B and previewContext1A) at each contrast setting, with Standard
 * and High saturation, and compares their output with the pins under "meter" and "liveView". The
 * meter's pins date from 4.10 and must not move unless exposure decisions are meant to change; the
 * live view's date from 4.11 (TONEINPUT411) and move with the photo look. It writes what it produced
 * to actual-meter.json next to {@code M10R_GOLDEN_RECORD}.
 */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, application = Application.class)
public class M10RGoldenRenderTest {
    static final String REVISION = "M10RGOLDENRENDER410";
    static final int W = M9GoldenRenderTest.W, H = M9GoldenRenderTest.H;
    static final int W50 = M9GoldenRenderTest.W50, H50 = M9GoldenRenderTest.H50;
    /** Largest difference, in 8-bit code values, between the 50 MP and 12.5 MP chart patches. */
    static final double PATCH_TOLERANCE_50MP = 1.0;
    static final long TIMESTAMP = 1_000_000_000L;
    static final float[] DAYLIGHT = M9GoldenRenderTest.NEUTRAL;
    /** As-shot neutral of CIE illuminant A through the golden sensor's calibration and CM1. */
    static final float[] TUNGSTEN = {0.8009f, 1.0f, 0.4356f};
    static final String[] LIBRARIES = {"libm10rjpeg170.so", "libm10rcolour3h.so", "libm10rcolour3i.so",
            "libm10rsaturation159.so", "libm10rtungsten3j.so", "libm10rexposureprep.so", "libm10rfirmwareshadow.so",
            "libm10rperspective175.so", "libm10ramaze.so", "libopencv_java4.so"};

    /** How the capture asks for white balance, and whether the RAW frame is bound to its capture. */
    enum White { AUTO_BOUND, AUTO_UNBOUND, MANUAL }

    /** One render case: a scene, the capture conditions and the M10-R settings. */
    static final class Case {
        final String name;
        String scene = "patches";
        int width = W, height = H, iso = 200, rotation = 0;
        long exposureNs = 8_000_000L;
        White white = White.AUTO_BOUND;
        float[] neutral = DAYLIGHT;
        boolean auto449, flatLight453, identified485;
        float[] reportedNeutral;
        String contrast = "standard", saturation = "standard", sharpness = "1";

        Case(String name) { this.name = "m10r/" + name; }
        Case scene(String s) { scene = s; return this; }
        Case size(int w, int h) { width = w; height = h; return this; }
        Case iso(int i, long ns) { iso = i; exposureNs = ns; return this; }
        Case rotation(int r) { rotation = r; return this; }
        Case white(White w) { white = w; return this; }
        Case tungsten() { neutral = TUNGSTEN; return this; }
        Case contrast(String c) { contrast = c; return this; }
        Case saturation(String s) { saturation = s; return this; }
        Case sharpness(String s) { sharpness = s; return this; }
    }

    static List<Case> cases() {
        List<Case> c = new ArrayList<>();
        c.add(new Case("patches"));
        c.add(new Case("ramp").scene("ramp"));
        c.add(new Case("lowlight").scene("lowlight").iso(3200, 33_000_000L));
        c.add(new Case("highcontrast").scene("highcontrast").iso(100, 2_000_000L));
        c.add(new Case("midtones").scene("midtones"));
        c.add(new Case("contrast-low").contrast("low"));
        c.add(new Case("contrast-high").contrast("high"));
        c.add(new Case("saturation-low").saturation("low"));
        c.add(new Case("saturation-high").saturation("high"));
        c.add(new Case("sharpness-low").sharpness("0"));
        c.add(new Case("sharpness-high").sharpness("2"));
        // The detail step has three ISO bands (up to 160, up to 640, above); ISO 200 is the middle one.
        c.add(new Case("iso100").iso(100, 8_000_000L));
        c.add(new Case("iso3200").iso(3200, 8_000_000L));
        c.add(new Case("iso100-sharpness-high").iso(100, 8_000_000L).sharpness("2"));
        c.add(new Case("iso3200-sharpness-high").iso(3200, 8_000_000L).sharpness("2"));
        c.add(new Case("all-high").contrast("high").saturation("high").sharpness("2"));
        c.add(new Case("all-low").contrast("low").saturation("low").sharpness("0"));
        c.add(new Case("tungsten").tungsten());
        c.add(new Case("tungsten-lowlight").scene("lowlight").tungsten().iso(3200, 33_000_000L));
        c.add(new Case("white-unbound").white(White.AUTO_UNBOUND));
        c.add(new Case("white-manual").white(White.MANUAL));
        c.add(new Case("rotate90").rotation(90));
        c.add(new Case("rotate180").rotation(180));
        c.add(new Case("rotate270").rotation(270));
        c.add(new Case("patches-50mp").size(W50, H50));
        c.add(new Case("white-manual-50mp").white(White.MANUAL).size(W50, H50));
        return c;
    }

    private Object previousApp, previousKeys;

    /** The renderer reads its tables and the white-balance profiles through PhotonCamera's assets. */
    @Before
    public void installApplication() throws Exception {
        Field f = PhotonCamera.class.getDeclaredField("sPhotonCamera");
        f.setAccessible(true);
        previousApp = f.get(null);
        PhotonCamera app = mock(PhotonCamera.class);
        android.content.res.Resources resources = RuntimeEnvironment.getApplication().getResources();
        when(app.getResources()).thenReturn(resources);
        when(app.getAssets()).thenReturn(resources.getAssets());
        Field loader = PhotonCamera.class.getDeclaredField("mAssetLoader");
        loader.setAccessible(true);
        loader.set(app, new AssetLoader(RuntimeEnvironment.getApplication()));
        f.set(null, app);
        // Settings at their first-run state; the M10-R settings come with each capture instead.
        Field keys = PreferenceKeys.class.getDeclaredField("preferenceKeys");
        keys.setAccessible(true);
        previousKeys = keys.get(null);
        SettingsManager manager = new SettingsManager(RuntimeEnvironment.getApplication());
        PreferenceKeys.initialise(manager);
        manager.getDefaultPreferences().edit().clear().commit();
    }

    @After
    public void restoreApplication() throws Exception {
        Field f = PhotonCamera.class.getDeclaredField("sPhotonCamera");
        f.setAccessible(true);
        f.set(null, previousApp);
        Field keys = PreferenceKeys.class.getDeclaredField("preferenceKeys");
        keys.setAccessible(true);
        keys.set(null, previousKeys);
    }

    @Test
    public void theM10RRendersTheGoldenScenesBitForBit() throws Exception {
        String natives = System.getenv("M10R_GOLDEN_NATIVES");
        boolean present = natives != null;
        for (String lib : LIBRARIES) present &= natives != null && new File(natives, lib).isFile();
        assumeTrue("M10R_GOLDEN_NATIVES not set; M10-R golden render skipped", present);
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        System.out.println(REVISION + " java " + System.getProperty("java.version") + " " + System.getProperty("java.vendor")
                + ", OpenCV " + org.opencv.core.Core.VERSION + ", " + Runtime.getRuntime().availableProcessors() + " CPUs");

        checkAutoWhite449();
        Map<String, String> actual = new TreeMap<>();
        Map<String, String> sizes = new TreeMap<>();
        Map<String, String> whites = new TreeMap<>();
        Map<String, double[][]> patchMeans = new TreeMap<>();
        for (Case c : cases()) {
            long started = System.nanoTime();
            Rendered r = render(c, -1);
            long renderMs = (System.nanoTime() - started) / 1_000_000L;
            actual.put(c.name, M9GoldenRenderTest.hash(r.bitmap));
            sizes.put(c.name, r.bitmap.getWidth() + "x" + r.bitmap.getHeight());
            whites.put(c.name, r.white);
            M9GoldenRenderTest.preview(c.name, r.bitmap);
            M9GoldenRenderTest.assertPlausible(c.name, r.bitmap);
            // M10RONEPASS496: a refused photo falls back to the bands and looks the same, so ask for the route.
            assertEquals(c.name + ": reconstruction and colour route", c.saturation.equals("standard") ? "applied" : "other_settings",
                    r.diagnostics.getJSONObject("onePass496").getString("status"));
            // M10RTILES502: the noise step says which tiles it went through.
            assertTrue(c.name + ": noise step in tiles", r.diagnostics.getJSONObject("detail4A").getInt("tiles502") > 0);
            if (c.name.startsWith("m10r/white-manual")) patchMeans.put(c.name, M9GoldenRenderTest.patchMeans(r.bitmap));
            r.bitmap.recycle();
            System.out.println(REVISION + " " + c.name + " " + sizes.get(c.name) + " " + actual.get(c.name)
                    + " white " + r.white + " (" + c.width + "x" + c.height + " RAW, " + renderMs + " ms)");
        }

        // The harness reaches each white-balance path a phone capture can take. A bound frame may
        // still fall back when the selector finds nothing in the scene it can measure, but never
        // because the binding was missing; the chart must always take the same-frame path.
        for (Case c : cases()) {
            String w = whites.get(c.name);
            if (c.white == White.AUTO_BOUND) {
                assertTrue(c.name + ": bound frame treated as unbound: " + w,
                        w.equals("APPLIED/tintGuard") || (w.startsWith("BASELINE/") && !w.contains("RAW_FRAME_UNBOUND")));
                if (c.scene.equals("patches")) {
                    assertEquals(c.name + ": the chart should take the same-frame white balance with its tint guard",
                            "APPLIED/tintGuard", w);
                }
            } else if (c.white == White.AUTO_UNBOUND) {
                // Without the camera's identity the selector has no profile it may use for the frame.
                assertEquals(c.name + ": unbound frame should fall back to the camera's white",
                        "BASELINE/VENDOR_CAPTURE_RESULT/NO_USABLE_STREAM_PROFILE", w);
            } else {
                assertTrue(c.name + ": manual white balance should use the requested gains, got " + w,
                        w.startsWith("BASELINE/MANUAL"));
            }
        }

        // Each setting and condition reaches the picture.
        String base = actual.get("m10r/patches");
        for (Case c : cases()) {
            if (!c.name.equals("m10r/patches") && c.scene.equals("patches") && c.width == W) {
                assertNotEquals(c.name + " renders the same as m10r/patches: its setting had no effect", base, actual.get(c.name));
            }
        }

        // The 50 MP readout renders the chart with the same colour and tone as 12.5 MP. The white is
        // held fixed (manual) for this: the automatic selector reads single RAW samples and, on
        // this chart, moves between about 4860 K and 5160 K with the noise alone, at either size.
        double worst = M9GoldenRenderTest.maxPatchDifference(patchMeans.get("m10r/white-manual"),
                patchMeans.get("m10r/white-manual-50mp"));
        System.out.println(REVISION + " 50 MP vs 12.5 MP largest patch difference "
                + String.format(Locale.ROOT, "%.3f", worst) + " code values");
        assertTrue("50 MP chart differs from 12.5 MP by " + worst + " code values", worst <= PATCH_TOLERANCE_50MP);

        // The same input renders identically again after every other case, so no state carries over.
        Case first = cases().get(0);
        Rendered again = render(first, -1);
        assertEquals("repeat render differs: " + first.name, actual.get(first.name), M9GoldenRenderTest.hash(again.bitmap));
        again.bitmap.recycle();
        // A single flipped bit in the RAW changes the output: the check is sensitive.
        Rendered flipped = render(first, (first.height / 2) * first.width + first.width / 2);
        assertNotEquals("one-bit RAW change not detected: " + first.name, actual.get(first.name),
                M9GoldenRenderTest.hash(flipped.bitmap));
        flipped.bitmap.recycle();

        JSONObject record = new JSONObject().put("revision", REVISION).put("width", W).put("height", H)
                .put("java", System.getProperty("java.version")).put("opencv", org.opencv.core.Core.VERSION);
        JSONObject hashes = new JSONObject();
        for (Map.Entry<String, String> e : actual.entrySet()) hashes.put(e.getKey(), e.getValue());
        record.put("sha256", hashes);
        JSONObject dims = new JSONObject();
        for (Map.Entry<String, String> e : sizes.entrySet()) dims.put(e.getKey(), e.getValue());
        record.put("outputSize", dims);
        JSONObject white = new JSONObject();
        for (Map.Entry<String, String> e : whites.entrySet()) white.put(e.getKey(), e.getValue());
        record.put("whiteBalance", white);
        String recordPath = System.getenv("M10R_GOLDEN_RECORD");
        if (recordPath != null) Files.write(new File(recordPath).toPath(), (record.toString(2) + "\n").getBytes(StandardCharsets.UTF_8));

        String expectedPath = System.getenv("M10R_GOLDEN_EXPECTED");
        if (expectedPath != null) {
            JSONObject pinned = new JSONObject(new String(Files.readAllBytes(new File(expectedPath).toPath()), StandardCharsets.UTF_8));
            List<String> problems = new ArrayList<>();
            compare(pinned.getJSONObject("sha256"), actual, "", problems);
            compare(pinned.getJSONObject("whiteBalance"), whites, "white balance ", problems);
            assertTrue("M10-R golden render changed:\n" + String.join("\n", problems), problems.isEmpty());
        }
    }

    @Test
    public void theExposureMeterAndLiveViewRenderAsPinned() throws Exception {
        String natives = System.getenv("M10R_GOLDEN_NATIVES");
        boolean present = natives != null;
        for (String lib : LIBRARIES) present &= natives != null && new File(natives, lib).isFile();
        assumeTrue("M10R_GOLDEN_NATIVES not set; M10-R meter and live-view check skipped", present);
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());

        CameraCharacteristics chars = characteristics(4096, 3072);
        float[] n = M9GoldenRenderTest.NEUTRAL;
        Map<CaptureResult.Key<?>, Object> v = new LinkedHashMap<>();
        v.put(CaptureResult.SENSOR_NEUTRAL_COLOR_POINT, new Rational[] {
                new Rational(Math.round(n[0] * 1_000_000), 1_000_000), new Rational(1, 1),
                new Rational(Math.round(n[2] * 1_000_000), 1_000_000)});
        v.put(CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP, M9GoldenRenderTest.shadingMap());
        v.put(CaptureResult.SENSOR_SENSITIVITY, 200);
        v.put(CaptureResult.SENSOR_EXPOSURE_TIME, 8_000_000L);
        v.put(CaptureResult.SENSOR_TIMESTAMP, 1_000_000_000L);
        v.put(CaptureResult.LENS_APERTURE, 1.63f);
        v.put(CaptureResult.CONTROL_AWB_MODE, CaptureRequest.CONTROL_AWB_MODE_AUTO);
        v.put(CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL, new float[] {64, 64, 64, 64});
        v.put(CaptureResult.SENSOR_DYNAMIC_WHITE_LEVEL, 1023);
        CaptureResult result = mock(CaptureResult.class);
        CaptureRequest request = mock(CaptureRequest.class);
        when(result.get(any())).thenAnswer(inv -> v.get(inv.getArgument(0)));
        when(result.getFrameNumber()).thenReturn(7L);
        when(result.getRequest()).thenReturn(request);
        when(request.get(CaptureRequest.CONTROL_AWB_MODE)).thenReturn(CaptureRequest.CONTROL_AWB_MODE_AUTO);
        CameraManager cameras = mock(CameraManager.class);
        when(cameras.getCameraIdList()).thenReturn(new String[] {"0"});
        when(cameras.getCameraCharacteristics("0")).thenReturn(chars);
        M10RRawCapabilities4A.Snapshot inventory = M10RRawCapabilities4A.discover(cameras, Collections.singletonList("0"));
        when(request.getTag()).thenReturn(new M10RRawBinding4A.CameraContext("0", "0", "0", "0", false, inventory));

        // 40 levels per channel, spaced as a 2.2 gamma, on the 16-bit scale the contexts take.
        int levels = 40;
        short[] rgb = new short[levels * levels * levels * 3];
        int[] lv = new int[levels];
        for (int k = 0; k < levels; k++) lv[k] = (int) Math.round(65535 * Math.pow(k / (levels - 1.0), 2.2));
        int p = 0;
        for (int r = 0; r < levels; r++) for (int g = 0; g < levels; g++) for (int b = 0; b < levels; b++) {
            rgb[p++] = (short) lv[r]; rgb[p++] = (short) lv[g]; rgb[p++] = (short) lv[b];
        }
        Class<?> levelClass = Class.forName("com.particlesdevs.photoncamera.m10r.M10RContrast4B$Level");
        Method meter = M10RNativeRenderer.class.getDeclaredMethod("exposureContext1B",
                CameraCharacteristics.class, CaptureResult.class, String.class, levelClass);
        Method preview = M10RNativeRenderer.class.getDeclaredMethod("previewContext1A",
                CameraCharacteristics.class, CaptureResult.class, String.class, levelClass);
        meter.setAccessible(true);
        preview.setAccessible(true);
        Map<String, String> meterHashes = new TreeMap<>(), liveHashes = new TreeMap<>();
        for (String contrast : new String[] {"LOW", "STANDARD", "HIGH"}) {
            @SuppressWarnings({"unchecked", "rawtypes"})
            Object level = Enum.valueOf((Class) levelClass, contrast);
            for (Method m : new Method[] {meter, preview}) {
                Object context = m.invoke(null, chars, result, "0", level);
                Method render = context.getClass().getDeclaredMethod("render", short[].class, double.class, M10RSaturation.class);
                render.setAccessible(true);
                for (M10RSaturation sat : new M10RSaturation[] {M10RSaturation.STANDARD, M10RSaturation.HIGH}) {
                    int[] out = (int[]) render.invoke(context, rgb, 1.0, sat);
                    ByteBuffer bytes = ByteBuffer.allocate(out.length * 4).order(ByteOrder.LITTLE_ENDIAN);
                    bytes.asIntBuffer().put(out);
                    StringBuilder hex = new StringBuilder();
                    for (byte x : MessageDigest.getInstance("SHA-256").digest(bytes.array())) hex.append(String.format("%02x", x));
                    long sum = 0;
                    for (int x : out) sum += ((x >> 16) & 255) + ((x >> 8) & 255) + (x & 255);
                    String key = contrast.toLowerCase(Locale.ROOT) + "-contrast/" + sat.name().toLowerCase(Locale.ROOT) + "-saturation";
                    (m == meter ? meterHashes : liveHashes).put(key, hex.toString());
                    System.out.println(REVISION + " " + (m == meter ? "meter" : "live view") + " " + key + " " + hex
                            + String.format(Locale.ROOT, " mean code %.3f", sum / (3.0 * out.length)));
                }
            }
        }
        assertNotEquals("the meter and the live view render alike; the check would not tell them apart",
                meterHashes.get("standard-contrast/standard-saturation"), liveHashes.get("standard-contrast/standard-saturation"));

        String recordPath = System.getenv("M10R_GOLDEN_RECORD");
        if (recordPath != null) {
            JSONObject record = new JSONObject().put("revision", REVISION).put("meter", new JSONObject(meterHashes))
                    .put("liveView", new JSONObject(liveHashes));
            File out = new File(new File(recordPath).getAbsoluteFile().getParentFile(), "actual-meter.json");
            Files.write(out.toPath(), (record.toString(2) + "\n").getBytes(StandardCharsets.UTF_8));
        }
        String expectedPath = System.getenv("M10R_GOLDEN_EXPECTED");
        if (expectedPath != null) {
            JSONObject pinned = new JSONObject(new String(Files.readAllBytes(new File(expectedPath).toPath()), StandardCharsets.UTF_8));
            List<String> problems = new ArrayList<>();
            compare(pinned.getJSONObject("meter"), meterHashes, "exposure meter ", problems);
            compare(pinned.getJSONObject("liveView"), liveHashes, "live view ", problems);
            assertTrue("M10-R exposure meter or live view changed:\n" + String.join("\n", problems), problems.isEmpty());
        }
    }

    static void compare(JSONObject pinned, Map<String, String> actual, String what, List<String> problems) {
        TreeSet<String> names = new TreeSet<>(actual.keySet());
        java.util.Iterator<String> it = pinned.keys();
        while (it.hasNext()) names.add(it.next());
        for (String name : names) {
            String want = pinned.optString(name, null), got = actual.get(name);
            if (want == null) problems.add(name + ": " + what + "not pinned (got " + got + ")");
            else if (got == null) problems.add(name + ": " + what + "pinned but not rendered");
            else if (!want.equals(got)) problems.add(name + ": " + what + "expected " + want + ", got " + got);
        }
    }

    // Distributed grey patches at different levels, interleaved with colours.
    // This synthetic sensor is the existing golden camera with no peer scale.
    private static ByteBuffer warmScene453() {
        int black = M9GoldenRenderTest.BLACK, range = M9GoldenRenderTest.WHITE - black;
        ByteBuffer raw = ByteBuffer.allocateDirect(2 * W * H).order(ByteOrder.LITTLE_ENDIAN);
        int[][] codes = new int[352][4];
        for (int i = 0; i < 352; i++) {
            double level = (.08 + (i % 11) * (350.0 / 15000));
            double[] patch = M9GoldenRenderTest.PATCHES[(i * 11) % 24];
            for (int phase = 0; phase < 4; phase++) {
                int channel = phase == 0 ? 0 : phase == 3 ? 2 : 1;
                double ratio = channel == 0 ? .90 : channel == 2 ? .40 : 1;
                double reflectance = i % 5 < 3 ? 1 : patch[channel] * (.8 / level);
                codes[i][phase] = black + (int)Math.round(range * level * ratio * reflectance);
            }
        }
        for (int y = 0; y < H; y++) {
            int row = Math.min(15, Math.max(0, (y - 16) * 16 / (H - 32)));
            for (int x = 0; x < W; x++) {
                int col = Math.min(21, Math.max(0, (x - 16) * 22 / (W - 32)));
                raw.putShort((short)codes[row * 22 + col][(y & 1) * 2 + (x & 1)]);
            }
        }
        raw.rewind();
        return raw;
    }

    // warmScene453 has no optical falloff. The sampled grid and the full RAW
    // therefore see the same ratios without modelling a particular lens.
    private static android.hardware.camera2.params.LensShadingMap uniformShading453() throws Exception {
        int rows = M9GoldenRenderTest.SHADING_ROWS, cols = M9GoldenRenderTest.SHADING_COLS;
        float[] gains = new float[4 * rows * cols];
        java.util.Arrays.fill(gains, 1f);
        var constructor = android.hardware.camera2.params.LensShadingMap.class
                .getDeclaredConstructor(float[].class, int.class, int.class);
        constructor.setAccessible(true);
        return constructor.newInstance(gains, rows, cols);
    }

    private static void checkWarm453() throws Exception {
        Case warm = new Case("auto453-warm").iso(800, 36_000_000L);
        warm.auto449 = true;
        warm.flatLight453 = true;
        warm.neutral = new float[]{.90f, 1, .40f};
        Rendered first = render(warm, warmScene453());
        JSONObject decision = first.diagnostics.getJSONObject("m10rPhotoWhiteBalance");
        assertEquals(decision.toString(), "M10R_AUTO_RAW", decision.getString("route449"));
        assertTrue(decision.toString(), decision.getBoolean("warmAuto453"));
        double k = decision.getDouble("targetKelvin");
        assertTrue(k >= 2500 && k < 2856);
        JSONObject trial = first.diagnostics.getJSONObject("m10rWbSelector3Y").getJSONObject("peerCalibrationTrial");
        assertEquals("A", trial.getString("targetMatrixEndpoint"));
        assertTrue(trial.getJSONObject("warmCheck453").getBoolean("verified"));
        String hash = M9GoldenRenderTest.hash(first.bitmap);
        first.bitmap.recycle();
        // Identical RAW, with a deliberately unrelated phone white.
        warm.reportedNeutral = DAYLIGHT;
        Rendered other = render(warm, warmScene453());
        assertEquals("Warm Auto followed the phone white", hash, M9GoldenRenderTest.hash(other.bitmap));
        JSONObject second = other.diagnostics.getJSONObject("m10rPhotoWhiteBalance");
        assertEquals(decision.getJSONArray("physicalAsShotNeutral").toString(),
                second.getJSONArray("physicalAsShotNeutral").toString());
        other.bitmap.recycle();
        System.out.println(REVISION + " auto453-warm " + hash + " " + decision);
    }

    // Keep the complete legacy pins and exercise the integrated M9Cam request tag too.
    private static void checkAutoWhite449() throws Exception {
        for (Case c : new Case[]{new Case("auto449-daylight"), new Case("auto449-tungsten").tungsten(),
                new Case("auto449-50mp").size(W50,H50)}) {
            c.auto449 = true;
            Rendered first = render(c, -1);
            assertEquals(c.name, "APPLIED/unguarded", first.white);
            JSONObject decision = first.diagnostics.getJSONObject("m10rPhotoWhiteBalance");
            assertEquals("M10R_AUTO_RAW", decision.getString("route449"));
            assertEquals("IMAGE_AND_SOURCE_RESULT_BOUND",
                    first.diagnostics.getJSONObject("rawBinding4A").getString("status"));
            String hash = M9GoldenRenderTest.hash(first.bitmap);
            first.bitmap.recycle();
            System.out.println(REVISION + " " + c.name + " " + hash + " " + decision);
            if (c.width == W50) continue;
            // The RAW and calibration are identical. Only Camera2's neutral changes.
            c.reportedNeutral = c.neutral == DAYLIGHT ? TUNGSTEN : DAYLIGHT;
            Rendered other = render(c, -1);
            assertEquals(c.name, "APPLIED/unguarded", other.white);
            assertEquals(c.name + " followed the phone white", hash, M9GoldenRenderTest.hash(other.bitmap));
            other.bitmap.recycle();
        }
        checkWarm453();
        Case manual = new Case("manual449").white(White.MANUAL);
        manual.auto449 = true;
        Rendered retained = render(manual, -1);
        assertEquals("BASELINE/MANUAL_CAPTURE_REQUEST_GAINS/AUTO_WB_NOT_ACTIVE", retained.white);
        retained.bitmap.recycle();
    }

    /**
     * WHITE485: a lens registered with one red number per calibration light. The photo, its DNG and
     * the live view (compared inside render) use the middle selector answer and both numbers.
     */
    @Test
    public void aRegisteredLensUsesTheMiddleWhiteInThePhotoDngAndLiveView() throws Exception {
        String natives = System.getenv("M10R_GOLDEN_NATIVES");
        boolean present = natives != null;
        for (String lib : LIBRARIES) present &= natives != null && new File(natives, lib).isFile();
        assumeTrue("M10R_GOLDEN_NATIVES not set; M10-R registered lens check skipped", present);
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        double lampRed = .97, daylightRed = 1.03;
        CameraCharacteristics chars = characteristics(W, H);
        for (Case c : new Case[]{new Case("white485-daylight"), new Case("white485-tungsten").tungsten()}) {
            c.auto449 = c.identified485 = true;
            Rendered plain = render(c, -1);
            JSONObject none = plain.diagnostics.getJSONObject("m10rPhotoWhiteBalance").getJSONObject("whiteFix481");
            assertEquals("NO_NUMBERS_FOR_THIS_LENS", none.getString("status"));
            String before = M9GoldenRenderTest.hash(plain.bitmap);
            plain.bitmap.recycle();
            try (AutoCloseable registered = com.particlesdevs.photoncamera.m10r.M10RWhiteFix481Test
                    .register(chars, plain.diagnostics, lampRed, daylightRed)) {
                Rendered r = render(c, -1);
                com.particlesdevs.photoncamera.m10r.M10RWhiteFix481Test.checkPhoto(chars, r.diagnostics, r.dngProfile,
                        lampRed, daylightRed);
                String hash = M9GoldenRenderTest.hash(r.bitmap);
                assertNotEquals(c.name + ": the two numbers did not reach the picture", before, hash);
                System.out.println(REVISION + " " + c.name + " " + hash + " "
                        + r.diagnostics.getJSONObject("m10rPhotoWhiteBalance").getJSONObject("whiteFix481"));
                r.bitmap.recycle();
            }
        }
    }

    static final class Rendered {
        final Bitmap bitmap;
        final String white;
        final JSONObject diagnostics;
        final com.particlesdevs.photoncamera.m10r.M10RPhotoDngProfile dngProfile;
        Rendered(Bitmap bitmap, String white, JSONObject diagnostics,
                com.particlesdevs.photoncamera.m10r.M10RPhotoDngProfile dngProfile) {
            this.bitmap = bitmap; this.white = white; this.diagnostics = diagnostics; this.dngProfile = dngProfile;
        }
    }

    /** Renders one case through the production M10-R photo render. */
    static Rendered render(Case c, int flip) throws Exception {
        return render(c, c.neutral == DAYLIGHT ? M9GoldenRenderTest.scene(c.scene, flip, c.width, c.height)
                : scene(c.scene, c.neutral, flip, c.width, c.height));
    }

    static Rendered render(Case c, ByteBuffer raw) throws Exception {
        int w = c.width, h = c.height;
        ImageFrame frame = ImageFrame.borrowedRaw16(raw, w, h, TIMESTAMP);
        CameraCharacteristics chars = characteristics(w, h);

        boolean manual = c.white == White.MANUAL;
        int awb = manual ? CaptureRequest.CONTROL_AWB_MODE_OFF : CaptureRequest.CONTROL_AWB_MODE_AUTO;
        // Manual gains that put a daylight grey at about 5000 K rather than at the scene's own white.
        RggbChannelVector gains = new RggbChannelVector(1.85f, 1.0f, 1.0f, 1.75f);
        Map<CaptureResult.Key<?>, Object> v = new LinkedHashMap<>();
        float[] reported = c.reportedNeutral == null ? c.neutral : c.reportedNeutral;
        v.put(CaptureResult.SENSOR_NEUTRAL_COLOR_POINT, new Rational[] {
                rational(reported[0]), new Rational(1, 1), rational(reported[2])});
        v.put(CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP,
                c.flatLight453 ? uniformShading453() : M9GoldenRenderTest.shadingMap());
        v.put(CaptureResult.SENSOR_SENSITIVITY, c.iso);
        v.put(CaptureResult.SENSOR_EXPOSURE_TIME, c.exposureNs);
        v.put(CaptureResult.SENSOR_TIMESTAMP, TIMESTAMP);
        v.put(CaptureResult.LENS_APERTURE, 1.63f);
        v.put(CaptureResult.CONTROL_AWB_MODE, awb);
        v.put(CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL, new float[] {M9GoldenRenderTest.BLACK, M9GoldenRenderTest.BLACK,
                M9GoldenRenderTest.BLACK, M9GoldenRenderTest.BLACK});
        v.put(CaptureResult.SENSOR_DYNAMIC_WHITE_LEVEL, M9GoldenRenderTest.WHITE);
        if (c.identified485) { // as the phone reports, so that a registered lens can be matched
            v.put(CaptureResult.SENSOR_PIXEL_MODE, 0);
            v.put(CaptureResult.SENSOR_RAW_BINNING_FACTOR_USED, true);
        }
        if (manual) v.put(CaptureResult.COLOR_CORRECTION_GAINS, gains);
        CaptureResult result = mock(CaptureResult.class);
        CaptureRequest request = mock(CaptureRequest.class);
        when(result.get(any())).thenAnswer(inv -> v.get(inv.getArgument(0)));
        when(result.getFrameNumber()).thenReturn(7L);
        when(result.getRequest()).thenReturn(request);
        when(request.get(CaptureRequest.CONTROL_AWB_MODE)).thenReturn(awb);
        if (manual) when(request.get(CaptureRequest.COLOR_CORRECTION_GAINS)).thenReturn(gains);

        // RAW binding: a direct (non-logical) camera "0" whose image, result and request agree. The
        // save path always records the image's evidence; the unbound case lacks only the request's
        // camera identity, as when the capture cannot prove which camera made the RAW.
        com.particlesdevs.photoncamera.m10r.M10RAutoWhite449 session = null;
        Object owner = new Object();
        M10RRawBinding4A.CameraContext binding = null;
        if (c.white != White.AUTO_UNBOUND) {
            CameraManager cameras = mock(CameraManager.class);
            when(cameras.getCameraIdList()).thenReturn(new String[] {"0"});
            when(cameras.getCameraCharacteristics("0")).thenReturn(chars);
            M10RRawCapabilities4A.Snapshot inventory = M10RRawCapabilities4A.discover(cameras, Collections.singletonList("0"));
            binding = new M10RRawBinding4A.CameraContext("0", "0", "0", "0", false, inventory);
            if (!c.auto449) when(request.getTag()).thenReturn(binding);
            else session = com.particlesdevs.photoncamera.m10r.M10RAutoWhite449.configured(owner,cameras,"0","0",null);
        }
        Image image = mock(Image.class);
        Image.Plane plane = mock(Image.Plane.class);
        when(image.getFormat()).thenReturn(ImageFormat.RAW_SENSOR);
        when(image.getWidth()).thenReturn(w);
        when(image.getHeight()).thenReturn(h);
        when(image.getTimestamp()).thenReturn(TIMESTAMP);
        when(image.getCropRect()).thenReturn(new Rect(0, 0, w, h));
        when(image.getPlanes()).thenReturn(new Image.Plane[] {plane});
        when(plane.getRowStride()).thenReturn(w * 2);
        when(plane.getPixelStride()).thenReturn(2);
        when(plane.getBuffer()).thenReturn(raw.duplicate());
        frame.rawBinding4A = M10RRawBinding4A.ImageEvidence.captureOriginal(image)
                .withConversion(frame, false, "golden_direct_raw16", new Rect(0, 0, w, h));

        Map<String, Object> settings = new HashMap<>();
        settings.put("pref_save_raw_key", "1"); // JPEG and RAW: the RAW carries the look as a profile.
        settings.put("pref_m10r_contrast", c.contrast);
        settings.put("pref_m10r_saturation", c.saturation);
        settings.put("pref_m10r_jpg_sharpness", c.sharpness);
        settings.put("pref_m10r_perspective", "off");
        ProfileCapture.Snapshot snapshot = new ProfileCapture.Snapshot(RenderProfile.M10R, settings);
        if (c.auto449) {
            snapshot = com.particlesdevs.photoncamera.m10r.M10RAutoWhite449.freeze(snapshot,session,owner,"0");
            when(request.getTag()).thenReturn(snapshot);
        }
        ProfileCapture.bind(request, snapshot);

        M10RNativeRenderer.Result r = M10RNativeRenderer.render(frame, chars, result, request, c.rotation);
        assertTrue(c.name + ": no picture", r.bitmap != null);
        sharedLook499(c, r.dngLook);
        // M10RRUNS490: Java can write the rows too, so a native write that never runs would go unnoticed.
        JSONObject writes = r.diagnostics.getJSONObject("nativeRuns490");
        assertTrue(c.name + ": rows not written natively " + writes,
                writes.getInt("bandsWrittenNatively") > 0 && writes.getInt("bandsWrittenByJava") == 0);
        if (c.auto449 && !manual && c.width == W && c.reportedNeutral == null)
            com.particlesdevs.photoncamera.m10r.M10RAutoWhite449Test.checkPreview(chars,result,v,r.diagnostics);
        JSONObject decision = r.diagnostics.optJSONObject("m10rPhotoWhiteBalance");
        String white = "none";
        if (decision != null) {
            String status = decision.optString("status", "none");
            JSONObject guard = decision.optJSONObject("tintGuard160");
            if (status.equals("APPLIED")) white = status + (guard != null && guard.optBoolean("applied") ? "/tintGuard" : "/unguarded");
            else white = status + "/" + decision.optString("authority", "none") + "/" + decision.optString("reason", "none");
        }
        return new Rendered(r.bitmap, white, r.diagnostics, r.dngProfile);
    }

    private static final java.util.Set<String> LOOKS499 = new java.util.HashSet<>();

    /** 4.99 and later: the RAW's look is the same when several threads sample it (patches/rawsave499). */
    private static void sharedLook499(Case c, Object look) throws Exception {
        assertTrue(c.name + ": no profile for the RAW", look != null);
        if (!LOOKS499.add(c.contrast + "/" + c.saturation + "/" + (c.neutral == DAYLIGHT) + "/" + c.white)) return;
        Class<?> check;
        try {
            check = Class.forName("com.particlesdevs.photoncamera.processing.M10RLook499");
        } catch (ClassNotFoundException before499) {
            return;
        }
        System.out.println(REVISION + " " + c.name + " RAW profile: "
                + check.getMethod("check", look.getClass()).invoke(null, look));
    }

    static Rational rational(float x) {
        return new Rational(Math.round(x * 10000), 10000);
    }

    /** The golden calibration, with a single non-logical camera that delivers RAW. */
    static CameraCharacteristics characteristics(int w, int h) {
        CameraCharacteristics base = M9GoldenRenderTest.characteristics(w, h);
        CameraCharacteristics chars = mock(CameraCharacteristics.class);
        when(chars.get(any())).thenAnswer(inv -> {
            Object key = inv.getArgument(0);
            if (CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES.equals(key))
                return new int[] {CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_BACKWARD_COMPATIBLE,
                        CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_RAW};
            return base.get((CameraCharacteristics.Key<?>) key);
        });
        return chars;
    }

    /**
     * M9GoldenRenderTest.scene under another illuminant: the same scene, lens falloff and seeded
     * noise, seen through the given as-shot neutral instead of daylight's.
     */
    static ByteBuffer scene(String name, float[] neutral, int flip, int width, int height) {
        return scene(name, neutral, flip, width, height, 0x9C3D_0000L + name.hashCode());
    }

    static ByteBuffer scene(String name, float[] neutral, int flip, int width, int height, long seed) {
        M9GoldenRenderTest.Scene s = M9GoldenRenderTest.sceneFor(name);
        Random noise = new Random(seed);
        ByteBuffer raw = ByteBuffer.allocateDirect(width * height * 2).order(ByteOrder.LITTLE_ENDIAN);
        double range = M9GoldenRenderTest.WHITE - M9GoldenRenderTest.BLACK;
        double noiseSigma = name.equals("lowlight") ? 0.012 : 0.004;
        for (int y = 0; y < height; y++) {
            double ny = 2.0 * y / (height - 1) - 1;
            for (int x = 0; x < width; x++) {
                double nx = 2.0 * x / (width - 1) - 1;
                int channel = (y & 1) * 2 + (x & 1);
                double[] rgb = s.rgb((double) x / width, (double) y / height);
                double v = channel == 0 ? rgb[0] * neutral[0] : channel == 3 ? rgb[2] * neutral[2] : rgb[1];
                v = v / M9GoldenRenderTest.shadingGain(nx, ny, channel) + noiseSigma * noise.nextGaussian();
                int q = (int) Math.round(M9GoldenRenderTest.BLACK + Math.max(0, Math.min(1, v)) * range);
                if (y * width + x == flip) q ^= 1;
                raw.putShort((short) q);
            }
        }
        raw.rewind();
        return raw;
    }
}
