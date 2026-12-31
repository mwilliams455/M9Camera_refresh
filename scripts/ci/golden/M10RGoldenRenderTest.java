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

import com.particlesdevs.photoncamera.m10r.M10RLens517Test;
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
 *
 * <p>The pins older than 5.06 are taken with M10RSKINLOOK506 switched off, so they still say that nothing else moved.
 * The later ones, up to 5.19, have it on, as a new installation had then, and "liveViewSkin506" pins the live view that
 * way. From 5.20 it is off by default (SKINDEFAULT520): the cases named skin520 leave it alone, as a new installation does. The meter is rendered both ways against one pin: the look must not reach it.
 *
 * <p>The cases named colour519, and "liveViewColour519", have M10RPHONECOLOUR519 switched on, for a registered lens with
 * measured colours. In lamp light it must give the picture without it, and it must not reach the meter either. From 5.25 it
 * is on by default (LENSCOLOUR525): the other cases have it off, as up to 5.24, except those named lens525, which leave it
 * alone, and skin520-new-installation. Two of them have the estimate for lenses nobody measured.
 */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, application = Application.class)
public class M10RGoldenRenderTest {
    static final String REVISION = "M10RGOLDENRENDER410";
    static final String LENS_SWITCH = com.particlesdevs.photoncamera.m10r.M10RPhoneColour519.SWITCH;
    static final int W = M9GoldenRenderTest.W, H = M9GoldenRenderTest.H;
    static final int W50 = M9GoldenRenderTest.W50, H50 = M9GoldenRenderTest.H50;
    /** Largest difference, in 8-bit code values, between the 50 MP and 12.5 MP chart patches. */
    static final double PATCH_TOLERANCE_50MP = 1.0;
    /** The rougher preview in a RAW saved alone, in the same units, for one white. Another white is far outside this. */
    static final double RAW_ONLY_TOLERANCE_510 = 9;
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
        boolean auto449, flatLight453, identified485 = true;
        /**
         * LENS517: the app does not know this lens, and as on many phones the record says nothing of pixel mode or
         * binning. The other cases are of a registered lens whose matrices are right as they are.
         */
        boolean unknown517;
        /** LENS517: row factors by which the maker's matrices are off; the RAW stays that of the same sensor. */
        double[] lensError;
        float[] reportedNeutral;
        String contrast = "standard", saturation = "standard", sharpness = "1";
        /** M10RSKINLOOK506's setting with the photo; null for none, as when it was never touched, which is off. */
        String skin506 = "1";
        /** WHITE510's setting with the photo, or null for none, as when it was never touched. */
        String white510;
        /**
         * M10RPHONECOLOUR519's setting with the photo; null for none, as when it was never touched, which is on from 5.25
         * (LENSCOLOUR525). Off for the earlier pins, which were taken when that was the default.
         */
        String colour519 = "0";
        /** LENSCOLOUR525: the estimate is switched on, and the phone reports the colours of its own JPEGs. */
        boolean estimate525;
        /** LENSMATCH526: taken with a second lens that sees colours differently, and that its owner has matched to the registered one. */
        boolean matched526;
        Case matched526() { matched526 = auto449 = true; lensError = M9GoldenRenderTest.ROWS_526; return skin506(null).untouched525(); }
        /** LENSEVEN527: the second lens's automatic white is off as well. */
        boolean ownWhite527;
        Case ownWhite527() { ownWhite527 = true; return matched526(); }
        /** EVENCOLOUR538: the scene has put a tint into the phone's lens shading map. */
        boolean tinted538;
        Case tinted538() { tinted538 = true; return skin506(null).untouched525(); }
        /** EVENCORNERS545: in dim light, for which the phone brightens the corners less than the lens needs, and with "Even out dark corners" on. */
        boolean dim545;
        Case dim545() { dim545 = auto449 = true; return skin506(null).untouched525(); }
        /** M10RMETER528: how bright this mode's own meter wanted the RAW's middle, 0 to 1 of full scale; 0 for a photo without it. */
        double wanted528;
        /** What the meter adds is kept by the photo's time, and every case shares one RAW time but these. */
        long time = TIMESTAMP;
        Case wanted528(double level) { wanted528 = level; time = TIMESTAMP + 528 + Math.round(1000 * level); return skin506(null).untouched525(); }
        /** COLOURSPECKLE515's setting with the photo; null for none, as when it was never touched. Off for the earlier pins. */
        String speckle515 = "0";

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
        Case skin506(String s) { skin506 = s; return this; }
        Case colour519() { colour519 = "1"; return this; }
        Case untouched525() { colour519 = null; return this; }
        Case estimate525() { estimate525 = true; return this; }
        /** Whether the lens's colours are corrected in this photo. */
        boolean corrected525() { return !"0".equals(colour519) && (!unknown517 || estimate525) && (neutral != TUNGSTEN || matched526); }
        Case white510(String s) { white510 = s; auto449 = true; return this; }
        Case speckle515(String s) { speckle515 = s; return this; }
        Case unknown517(boolean matricesOff) {
            unknown517 = auto449 = true;
            identified485 = false;
            if (matricesOff) lensError = new double[] {1.3, 1, 1.2};
            return this;
        }
    }

    /** M10-R mode's own meter; null in the versions before 5.28. */
    static Class<?> meter528() {
        try {
            return Class.forName("com.particlesdevs.photoncamera.m10r.M10RMeter528");
        } catch (ClassNotFoundException before528) {
            return null;
        }
    }

    /** What the save does before it develops a photo, with what the meter had asked for in the photo's record. */
    private static void settle528(Case c, ByteBuffer raw, CameraCharacteristics chars, CaptureResult result) throws Exception {
        JSONObject meter = new JSONObject().put("wantedRawLevel", c.wanted528);
        meter528().getMethod("settle", JSONObject.class, ByteBuffer.class, int.class, int.class, CameraCharacteristics.class, CaptureResult.class, double.class)
                .invoke(null, new JSONObject().put("meter528", meter), raw, c.width, c.height, chars, result, 1.0);
        JSONObject photo = meter.getJSONObject("photo");
        System.out.println(REVISION + " " + c.name + " " + photo);
        double own = photo.getDouble("centreLevelAsExposed"), added = photo.getDouble("addedEv");
        if (c.wanted528 > own) {
            assertTrue(c.name + ": this photo should need a lift one can see " + photo, added > .5 && added < 2);
            assertEquals(c.name + ": the level the meter wanted", c.wanted528, photo.getDouble("centreLevel"), .005);
        } else assertEquals(c.name + ": the meter never darkens", 0, added, 0);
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
        for (Case before506 : c) before506.skin506("0");
        // M10RSKINLOOK506, by both ways a photo is developed (one pass, and the bands for other saturations).
        // Until 5.19 these left the switch alone, which was then on.
        c.add(new Case("skin506-patches"));
        c.add(new Case("skin506-switched-on").skin506("1"));
        c.add(new Case("skin506-ramp").scene("ramp"));
        c.add(new Case("skin506-highcontrast").scene("highcontrast").iso(100, 2_000_000L));
        c.add(new Case("skin506-saturation-high").saturation("high"));
        c.add(new Case("skin506-rotate270").rotation(270));
        c.add(new Case("skin506-tungsten").tungsten());
        c.add(new Case("skin506-lowlight").scene("lowlight").iso(3200, 33_000_000L));
        c.add(new Case("skin506-tungsten-lowlight").scene("lowlight").tungsten().iso(3200, 33_000_000L));
        c.add(new Case("skin506-patches-50mp").size(W50, H50));
        c.add(new Case("white510-daylight-in-tungsten").tungsten().white510("DAYLIGHT"));
        c.add(new Case("white510-tungsten-in-tungsten").tungsten().white510("TUNGSTEN"));
        c.add(new Case("white510-7000k-highcontrast").scene("highcontrast").iso(100, 2_000_000L).white510("KELVIN:7000"));
        // COLOURSPECKLE515. Every case above has it off, so their pins show that the switch gives the picture before 5.15.
        c.add(new Case("speckle515-patches").speckle515(null));
        c.add(new Case("speckle515-switched-on").speckle515("1"));
        c.add(new Case("speckle515-lowlight").scene("lowlight").iso(3200, 33_000_000L).speckle515(null));
        c.add(new Case("speckle515-tungsten-lowlight").scene("lowlight").tungsten().iso(3200, 33_000_000L).speckle515(null));
        c.add(new Case("speckle515-saturation-high").saturation("high").speckle515(null));
        c.add(new Case("speckle515-rotate270").rotation(270).speckle515(null));
        c.add(new Case("speckle515-patches-50mp").size(W50, H50).speckle515(null));
        // LENS517. Every case above is of a registered lens, so their pins show that those are what they were.
        for (boolean off : new boolean[] {false, true}) {
            String name = off ? "lens517-matrices-off" : "lens517-unknown";
            c.add(new Case(name).unknown517(off).speckle515(null));
            c.add(new Case(name + "-tungsten").tungsten().unknown517(off).speckle515(null));
            c.add(new Case(name + "-white-daylight-in-tungsten").tungsten().unknown517(off).white510("DAYLIGHT").speckle515(null));
        }
        // M10RPHONECOLOUR519. Every case above has it switched off, as it was by default up to 5.24.
        c.add(new Case("colour519-patches").colour519());
        c.add(new Case("colour519-highcontrast").scene("highcontrast").iso(100, 2_000_000L).colour519());
        c.add(new Case("colour519-saturation-high").saturation("high").colour519());
        c.add(new Case("colour519-lowlight").scene("lowlight").iso(3200, 33_000_000L).colour519());
        c.add(new Case("colour519-tungsten").tungsten().colour519());
        c.add(new Case("colour519-tungsten-lowlight").scene("lowlight").tungsten().iso(3200, 33_000_000L).colour519());
        c.add(new Case("colour519-patches-50mp").size(W50, H50).colour519());
        c.add(new Case("colour519-white-tungsten-in-daylight").white510("TUNGSTEN").colour519());
        // SKINDEFAULT520. A new installation, the same with the speckle step off, and M10RPHONECOLOUR519 on top of that.
        c.add(new Case("skin520-new-installation").skin506(null).speckle515(null).untouched525());
        c.add(new Case("skin520-patches").skin506(null));
        c.add(new Case("skin520-tungsten").tungsten().skin506(null));
        c.add(new Case("skin520-colour519").skin506(null).colour519());
        c.add(new Case("skin520-colour519-tungsten").tungsten().skin506(null).colour519());
        // LENSCOLOUR525. The correction left alone, and the estimate on a lens nobody measured, with and without a use for it.
        c.add(new Case("lens525-patches").skin506(null).untouched525());
        c.add(new Case("lens525-unknown").skin506(null).unknown517(false).untouched525());
        c.add(new Case("lens525-estimate").skin506(null).unknown517(false).untouched525().estimate525());
        c.add(new Case("lens525-estimate-tungsten").tungsten().skin506(null).unknown517(false).untouched525().estimate525());
        // LENSMATCH526.
        if (M9GoldenRenderTest.lensMatch526()) {
            c.add(new Case("match526").matched526());
            c.add(new Case("match526-white-daylight").matched526().white510("DAYLIGHT"));
            c.add(new Case("match526-tungsten-white-tungsten").tungsten().matched526().white510("TUNGSTEN"));
            if (M9GoldenRenderTest.lensEven527()) {
                c.add(new Case("even527").ownWhite527());
                c.add(new Case("even527-white-daylight").ownWhite527().white510("DAYLIGHT"));
            }
        }
        // EVENCOLOUR538.
        if (M9GoldenRenderTest.evenColour538()) {
            c.add(new Case("shade538").tinted538());
            c.add(new Case("shade538-white-daylight").tinted538().white510("DAYLIGHT"));
        }
        if (M9GoldenRenderTest.evenCorners545()) {
            c.add(new Case("corners545-tungsten").dim545().tungsten()); // In warm light Auto reads the map as well.
            c.add(new Case("corners545-white-daylight").dim545().white510("DAYLIGHT"));
        }
        // M10RMETER528: a photo whose RAW came out darker than the meter wanted, and one whose RAW is bright enough already.
        if (meter528() != null) {
            c.add(new Case("meter528-lifted").wanted528(.45));
            c.add(new Case("meter528-bright-enough").wanted528(.02));
        }
        return c;
    }

    private Object previousApp, previousKeys;
    private AutoCloseable lenses517;
    private SettingsManager settings506;
    private PhotonCamera theApp;

    /** The live switch, which the viewfinder follows; null leaves it untouched. */
    private void liveSkin506(String value) throws Exception { live(com.particlesdevs.photoncamera.m10r.M10RSkinLook506.SWITCH, value); }

    private void live(String key, String value) throws Exception {
        Field f = PhotonCamera.class.getDeclaredField("mSettingsManager");
        f.setAccessible(true);
        f.set(theApp, settings506);
        var edit = settings506.getDefaultPreferences().edit().remove(key);
        if (value != null) edit.putString(key, value);
        assertTrue(edit.commit());
    }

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
        theApp = app;
        // Settings at their first-run state; the M10-R settings come with each capture instead.
        Field keys = PreferenceKeys.class.getDeclaredField("preferenceKeys");
        keys.setAccessible(true);
        previousKeys = keys.get(null);
        SettingsManager manager = new SettingsManager(RuntimeEnvironment.getApplication());
        settings506 = manager;
        PreferenceKeys.initialise(manager);
        manager.getDefaultPreferences().edit().clear().commit();
        lenses517 = M10RLens517Test.registered(characteristics(W, H), characteristics(W50, H50));
    }

    @After
    public void restoreApplication() throws Exception {
        lenses517.close();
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
        String pinnedPath = System.getenv("M10R_GOLDEN_EXPECTED");
        JSONObject pins = pinnedPath == null ? new JSONObject() : new JSONObject(new String(
                Files.readAllBytes(new File(pinnedPath).toPath()), StandardCharsets.UTF_8)).getJSONObject("sha256");
        for (Case c : cases()) {
            long started = System.nanoTime();
            Rendered r = render(c, -1);
            long renderMs = (System.nanoTime() - started) / 1_000_000L;
            actual.put(c.name, M9GoldenRenderTest.hash(r.bitmap));
            if (pins.has(c.name) && !pins.getString(c.name).equals(actual.get(c.name)))
                System.out.println(REVISION + " " + c.name + " is not its pin. " + onceMore(c, r.bitmap));
            sizes.put(c.name, r.bitmap.getWidth() + "x" + r.bitmap.getHeight());
            whites.put(c.name, r.white);
            M9GoldenRenderTest.preview(c.name, r.bitmap);
            M9GoldenRenderTest.assertPlausible(c.name, r.bitmap);
            // M10RONEPASS496: a refused photo falls back to the bands and looks the same, so ask for the route.
            assertEquals(c.name + ": reconstruction and colour route", c.saturation.equals("standard") ? "applied" : "other_settings",
                    r.diagnostics.getJSONObject("onePass496").getString("status"));
            // M10RSKINLOOK506: off unless switched on, from 5.20.
            assertEquals(c.name + ": skin look", "1".equals(c.skin506),
                    r.diagnostics.getJSONObject("skinLook506").getBoolean("applied"));
            // M10RPHONECOLOUR519: on unless switched off, never in lamp light, and on another lens only by an estimate.
            assertEquals(c.name + ": the lens's colours", c.corrected525(),
                    r.diagnostics.getJSONObject("phoneColour519").getBoolean("applied"));
            // COLOURSPECKLE515: on unless switched off, and it ran.
            String speckle = r.diagnostics.getJSONObject("colourSpeckle515").getString("status");
            assertTrue(c.name + ": colour speckle " + speckle, "0".equals(c.speckle515) ? speckle.equals("OFF")
                    : speckle.equals("CLEANED") || speckle.equals("ALREADY_CLEAN"));
            // M10RTILES502: the noise step says which tiles it went through.
            assertTrue(c.name + ": noise step in tiles", r.diagnostics.getJSONObject("detail4A").getInt("tiles502") > 0);
            if (c.name.startsWith("m10r/white-manual") || c.matched526 || c.tinted538 || c.dim545) patchMeans.put(c.name, M9GoldenRenderTest.patchMeans(r.bitmap));
            if (c.dim545) white545.put(c.name, white545(r));
            r.bitmap.recycle();
            System.out.println(REVISION + " " + c.name + " " + sizes.get(c.name) + " " + actual.get(c.name)
                    + " white " + r.white + " (" + c.width + "x" + c.height + " RAW, " + renderMs + " ms)");
        }

        // The harness reaches each white-balance path a phone capture can take. A bound frame may
        // still fall back when the selector finds nothing in the scene it can measure, but never
        // because the binding was missing; the chart must always take the same-frame path.
        for (Case c : cases()) {
            String w = whites.get(c.name);
            if ((c.unknown517 || c.matched526 || c.dim545) && c.white510 == null) { // The app's own Auto, which has no tint guard on any lens.
                assertEquals(c.name + ": no white balance of its own", "APPLIED/unguarded", w);
            } else if (c.white510 != null) { // One of the camera's own whites: Auto is not asked.
                assertTrue(c.name + ": the chosen white was not used: " + w, w.startsWith("APPLIED/leica/["));
            } else if (c.white == White.AUTO_BOUND) {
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
        assertEquals("the skin look's default is off", base, actual.get("m10r/skin520-patches"));
        assertEquals("the skin look's default is off under a lamp", actual.get("m10r/tungsten"), actual.get("m10r/skin520-tungsten"));
        assertNotEquals("a new installation cleans colour speckle", base, actual.get("m10r/skin520-new-installation"));
        assertNotEquals("the lens's colours need the skin look", base, actual.get("m10r/skin520-colour519"));
        assertNotEquals("the lens's colours bring the skin look", actual.get("m10r/colour519-patches"), actual.get("m10r/skin520-colour519"));
        assertEquals("the lens's colours changed a lamp-lit photo", actual.get("m10r/tungsten"), actual.get("m10r/skin520-colour519-tungsten"));
        assertEquals("the correction's default is on", actual.get("m10r/skin520-colour519"), actual.get("m10r/lens525-patches"));
        if (meter528() != null) {
            assertEquals("a RAW that is bright enough stays as it is", actual.get("m10r/lens525-patches"), actual.get("m10r/meter528-bright-enough"));
            assertNotEquals("the meter's lift did nothing", actual.get("m10r/lens525-patches"), actual.get("m10r/meter528-lifted"));
            assertEquals("the meter changed the white balance", whites.get("m10r/lens525-patches"), whites.get("m10r/meter528-lifted"));
        }
        assertNotEquals("the estimate did nothing", actual.get("m10r/lens525-unknown"), actual.get("m10r/lens525-estimate"));
        assertEquals("the estimate changed the white balance", whites.get("m10r/lens525-unknown"), whites.get("m10r/lens525-estimate"));
        for (String name : new String[] {"new-installation", "patches", "colour519"})
            assertEquals(name + ": white balance", whites.get("m10r/patches"), whites.get("m10r/skin520-" + name));
        assertEquals("the speckle step's default is on", actual.get("m10r/speckle515-switched-on"), actual.get("m10r/speckle515-patches"));
        for (Case c : cases()) {
            if (c.name.startsWith("m10r/speckle515-") && !c.name.endsWith("switched-on")) {
                String without = c.name.replace("speckle515-", "skin506-");
                assertNotEquals(c.name + ": the speckle step had no effect", actual.get(without), actual.get(c.name));
            }
            if (c.name.startsWith("m10r/colour519-") && c.white510 == null) {
                String without = c.name.replace("colour519-", "skin506-");
                if (c.neutral == TUNGSTEN) assertEquals(c.name + ": the lens's colours changed a lamp-lit photo", actual.get(without), actual.get(c.name));
                else assertNotEquals(c.name + ": the lens's colours had no effect", actual.get(without), actual.get(c.name));
                assertEquals(c.name + ": the lens's colours changed the white balance", whites.get(without), whites.get(c.name));
            }
            if (c.name.startsWith("m10r/skin506-") && !c.name.endsWith("switched-on")) {
                String without = c.name.replace("skin506-", "");
                assertNotEquals(c.name + ": the skin look had no effect", actual.get(without), actual.get(c.name));
                assertEquals(c.name + ": the skin look changed the white balance", whites.get(without), whites.get(c.name));
            }
            if (!c.name.equals("m10r/patches") && !c.name.equals("m10r/skin520-patches") && c.scene.equals("patches") && c.width == W) {
                assertNotEquals(c.name + " renders the same as m10r/patches: its setting had no effect", base, actual.get(c.name));
            }
        }

        // LENSMATCH526: the matched lens's pictures are the registered lens's pictures, and without the match they are not. On a
        // white of the camera's own, for the reason given below.
        for (Case c : cases()) {
            if (!c.matched526 || c.white510 == null) continue;
            Case one = new Case("reference").skin506(null).untouched525().white510(c.white510);
            if (c.neutral == TUNGSTEN) one.tungsten();
            double[][] is = M9GoldenRenderTest.patchMeans(render(one, -1).bitmap);
            M9GoldenRenderTest.unmatched526 = true;
            double before;
            try {
                before = M9GoldenRenderTest.maxPatchDifference(is, M9GoldenRenderTest.patchMeans(render(c, -1).bitmap));
            } finally {
                M9GoldenRenderTest.unmatched526 = false;
            }
            double after = M9GoldenRenderTest.maxPatchDifference(is, patchMeans.get(c.name));
            System.out.println(REVISION + " " + c.name + String.format(Locale.ROOT,
                    ": largest patch difference between the two lenses %.2f code values, %.2f without the match", after, before));
            assertTrue(c.name + ": " + before + " to " + after, after <= M9GoldenRenderTest.MATCH_TOLERANCE_526 && before > 4 * after);
            M9GoldenRenderTest.greys526(c.name, is, patchMeans.get(c.name));
        }

        // EVENCOLOUR538: most of the tint is gone. On a white of the camera's own as well, since Auto looks at the RAW.
        for (Case c : cases()) {
            if (!c.tinted538 || c.white510 == null) continue;
            double[][][] other = new double[2][][];
            for (int i = 0; i < 2; i++) {
                M9GoldenRenderTest.plain538 = i == 1;
                try {
                    other[i] = M9GoldenRenderTest.patchMeans(render(c, -1).bitmap);
                } finally {
                    M9GoldenRenderTest.plain538 = null;
                }
            }
            M9GoldenRenderTest.even538(c.name, patchMeans.get(c.name), other[0], other[1]);
        }

        // EVENCORNERS545: the corners are as in bright light, and the photo's own white is the same one with the switch off.
        for (Case c : cases()) {
            if (!c.dim545) continue;
            double[][][] other = new double[2][][];
            for (int i = 0; i < 2; i++) {
                M9GoldenRenderTest.bright545 = i == 1;
                try {
                    Rendered r = render(c, -1);
                    other[i] = M9GoldenRenderTest.patchMeans(r.bitmap);
                    if (i == 0) assertEquals(c.name + ": white", white545.get(c.name), white545(r));
                    r.bitmap.recycle();
                } finally {
                    M9GoldenRenderTest.bright545 = null;
                }
            }
            if (c.white510 != null) M9GoldenRenderTest.even545(c.name, patchMeans.get(c.name), other[0], other[1]);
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
        Map<String, String> meterHashes = new TreeMap<>(), liveHashes = new TreeMap<>(), skinHashes = new TreeMap<>(),
                lensHashes = new TreeMap<>();
        for (int looks = 0; looks < 3; looks++) for (String contrast : new String[] {"LOW", "STANDARD", "HIGH"}) {
            boolean skin506 = looks > 0, colour519 = looks > 1;
            liveSkin506(skin506 ? "1" : null); // Untouched is off, and gives the pins from before 5.06.
            live(LENS_SWITCH, colour519 ? "1" : "0");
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
                    String before = (m == meter ? meterHashes : colour519 ? lensHashes : skin506 ? skinHashes : liveHashes).put(key, hex.toString());
                    if (m == meter && skin506) assertEquals((colour519 ? "the lens's colours" : "the skin look") + " reached the exposure meter " + key, before, hex.toString());
                    System.out.println(REVISION + " " + (m == meter ? "meter" : "live view") + (colour519 ? " colour519 " : skin506 ? " skin506 " : " ") + key + " " + hex
                            + String.format(Locale.ROOT, " mean code %.3f", sum / (3.0 * out.length)));
                }
            }
        }
        assertNotEquals("the meter and the live view render alike; the check would not tell them apart",
                meterHashes.get("standard-contrast/standard-saturation"), liveHashes.get("standard-contrast/standard-saturation"));
        for (String key : liveHashes.keySet())
            assertNotEquals("the skin look did not reach the live view " + key, liveHashes.get(key), skinHashes.get(key));
        for (String key : liveHashes.keySet())
            assertNotEquals("the lens's colours did not reach the live view " + key, skinHashes.get(key), lensHashes.get(key));
        System.out.println(REVISION + " the lens's colours and the skin look by every route: "
                + com.particlesdevs.photoncamera.m10r.M10RSkinRoutes506.check(chars, result, request, true));
        live(LENS_SWITCH, "0");
        System.out.println(REVISION + " skin look by every route: "
                + com.particlesdevs.photoncamera.m10r.M10RSkinRoutes506.check(chars, result, request));

        String recordPath = System.getenv("M10R_GOLDEN_RECORD");
        if (recordPath != null) {
            JSONObject record = new JSONObject().put("revision", REVISION).put("meter", new JSONObject(meterHashes))
                    .put("liveView", new JSONObject(liveHashes)).put("liveViewSkin506", new JSONObject(skinHashes))
                    .put("liveViewColour519", new JSONObject(lensHashes));
            File out = new File(new File(recordPath).getAbsoluteFile().getParentFile(), "actual-meter.json");
            Files.write(out.toPath(), (record.toString(2) + "\n").getBytes(StandardCharsets.UTF_8));
        }
        String expectedPath = System.getenv("M10R_GOLDEN_EXPECTED");
        if (expectedPath != null) {
            JSONObject pinned = new JSONObject(new String(Files.readAllBytes(new File(expectedPath).toPath()), StandardCharsets.UTF_8));
            List<String> problems = new ArrayList<>();
            compare(pinned.getJSONObject("meter"), meterHashes, "exposure meter ", problems);
            compare(pinned.getJSONObject("liveView"), liveHashes, "live view ", problems);
            compare(pinned.getJSONObject("liveViewSkin506"), skinHashes, "live view with the skin look ", problems);
            compare(pinned.getJSONObject("liveViewColour519"), lensHashes, "live view with the lens's colours ", problems);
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

    /** LENS517: on a lens nobody registered, the photo's white is at most 5 mired warmer or 15 cooler than the phone's. */
    private static void nearThePhone517(JSONObject decision) throws Exception {
        assertEquals(decision.toString(), "this_frame_517", decision.getString("profileId"));
        JSONObject near = decision.getJSONObject("nearPhone517");
        // The picture's kelvin is worked out in another way than the limits' mired, one or two apart.
        double moved = 1e6 / near.getDouble("kelvin") - near.getDouble("phoneMired");
        assertTrue("moved by " + moved + " mired: " + near, moved > -7 && moved < 17);
    }

    /**
     * LENS517: the matrices of many phones are off. The same RAW, developed through right ones and through ones that
     * are a third off in red and a fifth in blue, must have the same greys, on Auto and on the camera's own whites.
     */
    @Test
    public void anUnknownLensWhoseMatricesAreOffKeepsItsGreys() throws Exception {
        String natives = System.getenv("M10R_GOLDEN_NATIVES");
        boolean present = natives != null;
        for (String lib : LIBRARIES) present &= natives != null && new File(natives, lib).isFile();
        assumeTrue("M10R_GOLDEN_NATIVES not set; M10-R unknown lens check skipped", present);
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        StringBuilder wrong = new StringBuilder();
        for (boolean lamp : new boolean[] {false, true}) for (String white : new String[] {"AUTO", "TUNGSTEN", "DAYLIGHT"}) {
            double[][][] greys = new double[2][][];
            for (int off = 0; off < 2; off++) {
                Case c = new Case("lens517").unknown517(off == 1);
                if (lamp) c.tungsten();
                if (!white.equals("AUTO")) c.white510(white);
                Rendered r = render(c, -1);
                greys[off] = M9GoldenRenderTest.patchMeans(r.bitmap);
                r.bitmap.recycle();
                if (white.equals("AUTO")) nearThePhone517(r.diagnostics.getJSONObject("m10rPhotoWhiteBalance"));
            }
            double green = 0, blue = 0;
            for (int patch = 19; patch <= 21; patch++) { // the three middle greys: neither clipped nor nearly black
                double[] right = greys[0][patch], off = greys[1][patch];
                double red = off[0] - off[1] - (right[0] - right[1]), b = off[2] - off[1] - (right[2] - right[1]);
                green = Math.max(green, Math.abs(red + b) / 2);
                blue = Math.max(blue, Math.abs(red - b) / 2);
            }
            String line = String.format(Locale.ROOT, "%s in %s: green to magenta %.2f codes, blue to yellow %.2f", white,
                    lamp ? "lamplight" : "daylight", green, blue);
            System.out.println(REVISION + " lens517 " + line);
            if (green > GREEN_517 || blue > BLUE_517) wrong.append(line).append("; ");
        }
        assertEquals("greys moved", "", wrong.toString());
    }
    static final double GREEN_517 = 8, BLUE_517 = 14;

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

    private static CaptureResult lastResult;
    private static Map<CaptureResult.Key<?>, Object> lastValues;

    /**
     * WHITE510: one of the camera's own whites. The photo, its RAW and the viewfinder have the same one, and Auto and a
     * measured white are what they were. PRESETLIGHT514 (5.14): the phone's own white says what light the RAW was taken
     * in, so another light gives another picture; the chosen gains stay (M10RWhiteRoutes510 checks them each time).
     */
    @Test
    public void aChosenLeicaWhiteIsTheSameEverywhereAndLeavesAutoAlone() throws Exception {
        String natives = System.getenv("M10R_GOLDEN_NATIVES");
        boolean present = natives != null;
        for (String lib : LIBRARIES) present &= natives != null && new File(natives, lib).isFile();
        assumeTrue("M10R_GOLDEN_NATIVES not set; M10-R chosen white check skipped", present);
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        CameraCharacteristics chars = characteristics(W, H);
        Map<String, String> seen = new TreeMap<>();
        for (String white : new String[] {"DAYLIGHT", "TUNGSTEN", "KELVIN:4200"}) {
            live("pref_m10r_white_balance", white);
            String[] hashes = new String[2];
            for (int phone = 0; phone < 2; phone++) {
                Case c = new Case("white510").tungsten().white510(white);
                c.reportedNeutral = phone == 0 ? null : DAYLIGHT;
                Rendered r = render(c, -1);
                hashes[phone] = M9GoldenRenderTest.hash(r.bitmap);
                r.bitmap.recycle();
                System.out.println(REVISION + " white510 " + com.particlesdevs.photoncamera.m10r.M10RWhiteRoutes510.check(
                        chars, lastResult, lastValues, r.diagnostics, r.dngProfile));
            }
            for (String hash : hashes) assertTrue(white + " looks like another setting or another light", seen.put(hash, white) == null);
        }
        // Photos taken on Auto, or with a measured white, are what they were, even if the app is set to 4200 K by now.
        for (Case c : new Case[] {new Case("white510-auto").tungsten(), new Case("white510-auto"), new Case("white510-measured").white(White.MANUAL)}) {
            c.auto449 = true;
            live("pref_m10r_white_balance", null);
            Rendered without = render(c, -1);
            live("pref_m10r_white_balance", "KELVIN:4200");
            c.white510 = c.white == White.MANUAL ? "DAYLIGHT" : "AUTO";
            Rendered with = render(c, -1);
            assertEquals(c.name, M9GoldenRenderTest.hash(without.bitmap), M9GoldenRenderTest.hash(with.bitmap));
            assertEquals(c.name, without.white, with.white);
            assertTrue(c.name + " looks like a chosen white", !seen.containsKey(M9GoldenRenderTest.hash(with.bitmap)));
            without.bitmap.recycle();
            with.bitmap.recycle();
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
    /**
     * For a picture that is not its pin: renders it a second time and says where the two differ. The same again means
     * that the look changed; anything else that a render depends on more than its input. The check fails either way.
     */
    static String onceMore(Case c, Bitmap picture) throws Exception {
        int w = picture.getWidth(), h = picture.getHeight(), differing = 0;
        int[] one = new int[w * h], two = new int[w * h];
        picture.getPixels(one, 0, w, 0, 0, w, h);
        Rendered again = render(c, -1);
        again.bitmap.getPixels(two, 0, w, 0, 0, w, h);
        String hash = M9GoldenRenderTest.hash(again.bitmap);
        again.bitmap.recycle();
        StringBuilder where = new StringBuilder();
        for (int i = 0; i < one.length; i++) if (one[i] != two[i] && ++differing <= 24)
            where.append(String.format(Locale.ROOT, " (%d,%d) %06x then %06x", i % w, i / w, one[i] & 0xffffff, two[i] & 0xffffff));
        return differing == 0 ? "A second render is the same." : "A second render, " + hash + ", differs from the first in "
                + differing + " pixels:" + where;
    }

    static Rendered render(Case c, int flip) throws Exception {
        if (c.matched526) return render(c, M9GoldenRenderTest.scene526(c.scene, c.neutral, flip, c.width, c.height));
        return render(c, c.neutral == DAYLIGHT ? M9GoldenRenderTest.scene(c.scene, flip, c.width, c.height)
                : scene(c.scene, c.neutral, flip, c.width, c.height));
    }

    /** The brightness maps handed to one of the steps that read a photo's white from its RAW. */
    private static AutoCloseable readers545(String step, List<float[]> read) throws Exception {
        org.mockito.MockedStatic<?> m = org.mockito.Mockito.mockStatic(Class.forName("com.particlesdevs.photoncamera.m10r." + step), call -> {
            for (Object a : call.getArguments())
                if (a instanceof float[] && ((float[]) a).length == 4 * M9GoldenRenderTest.SHADING_ROWS * M9GoldenRenderTest.SHADING_COLS) read.add((float[]) a);
            return call.callRealMethod();
        });
        return m::close;
    }
    private static final Map<String, String> white545 = new LinkedHashMap<>();
    /** EVENCORNERS545: every number behind a photo's own white, without the times it took. */
    private static String white545(Rendered r) {
        return (r.white + " " + r.diagnostics.optJSONObject("m10rPhotoWhiteBalance")).replaceAll("\"\\w*(Ms|Ns|Nanos|Millis)\\w*\":[-0-9.Ee]+", "");
    }
    private static AutoCloseable match526;
    static Rendered render(Case c, ByteBuffer raw) throws Exception {
        if (c.matched526) try {
            return renderOnItsLens(c, raw);
        } finally {
            if (match526 != null) match526.close();
            match526 = null;
        }
        if (c.tinted538) try (AutoCloseable usual = M9GoldenRenderTest.usual538()) {
            Rendered r = renderOnItsLens(c, raw);
            M9GoldenRenderTest.told538(c.name, r.diagnostics);
            return r;
        }
        if (c.dim545) {
            List<float[]> read = new ArrayList<>();
            Rendered r;
            try (AutoCloseable known = M9GoldenRenderTest.known545(); AutoCloseable bright = readers545("M10RNeutral452", read); AutoCloseable shade = readers545("M10RShade455", read)) {
                r = renderOnItsLens(c, raw);
            }
            M9GoldenRenderTest.told545(c.name, r.diagnostics);
            // The white is read with the map as the phone sent it, whatever the photo is made with.
            float[] phone = new float[4 * M9GoldenRenderTest.SHADING_ROWS * M9GoldenRenderTest.SHADING_COLS];
            M9GoldenRenderTest.shade545().copyGainFactors(phone, 0);
            for (float[] map : read) org.junit.Assert.assertArrayEquals(c.name + ": the white was read with another map", phone, map, 0);
            assertEquals(c.name + ": whether its white was read from the RAW", c.white510 == null, !read.isEmpty());
            return r;
        }
        if (!c.unknown517) return renderOnItsLens(c, raw);
        try (AutoCloseable none = M10RLens517Test.registered()) { return renderOnItsLens(c, raw); }
    }

    private static Rendered renderOnItsLens(Case c, ByteBuffer raw) throws Exception {
        int w = c.width, h = c.height;
        ImageFrame frame = ImageFrame.borrowedRaw16(raw, w, h, c.time);
        CameraCharacteristics chars = c.lensError == null ? characteristics(w, h) : characteristics(w, h, c.lensError);

        boolean manual = c.white == White.MANUAL;
        int awb = manual ? CaptureRequest.CONTROL_AWB_MODE_OFF : CaptureRequest.CONTROL_AWB_MODE_AUTO;
        // Manual gains that put a daylight grey at about 5000 K rather than at the scene's own white.
        RggbChannelVector gains = new RggbChannelVector(1.85f, 1.0f, 1.0f, 1.75f);
        Map<CaptureResult.Key<?>, Object> v = new LinkedHashMap<>();
        float[] reported = c.matched526 ? M9GoldenRenderTest.says527(c.ownWhite527, M9GoldenRenderTest.second526(c.neutral)) : c.reportedNeutral == null ? c.neutral : c.reportedNeutral;
        v.put(CaptureResult.SENSOR_NEUTRAL_COLOR_POINT, new Rational[] {
                rational(reported[0]), new Rational(1, 1), rational(reported[2])});
        v.put(CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP,
                c.flatLight453 ? uniformShading453() : c.tinted538 ? M9GoldenRenderTest.shade538() : c.dim545 ? M9GoldenRenderTest.shade545() : M9GoldenRenderTest.shadingMap());
        v.put(CaptureResult.SENSOR_SENSITIVITY, c.iso);
        v.put(CaptureResult.SENSOR_EXPOSURE_TIME, c.exposureNs);
        v.put(CaptureResult.SENSOR_TIMESTAMP, c.time);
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
        if (c.estimate525) v.put(CaptureResult.COLOR_CORRECTION_TRANSFORM, M9GoldenRenderTest.jpeg525());
        CaptureResult result = mock(CaptureResult.class);
        CaptureRequest request = mock(CaptureRequest.class);
        when(result.get(any())).thenAnswer(inv -> v.get(inv.getArgument(0)));
        when(result.getFrameNumber()).thenReturn(7L);
        when(result.getRequest()).thenReturn(request);
        when(request.get(CaptureRequest.CONTROL_AWB_MODE)).thenReturn(awb);
        if (c.matched526) match526 = M9GoldenRenderTest.unmatched526 ? null : M9GoldenRenderTest.match526(characteristics(w, h),
                M9GoldenRenderTest.captureResult(200, c.neutral), c.neutral, chars, result, c.ownWhite527);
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
        when(image.getTimestamp()).thenReturn(c.time);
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
        if (c.skin506 != null) settings.put(com.particlesdevs.photoncamera.m10r.M10RSkinLook506.SWITCH, c.skin506);
        if (c.white510 != null) settings.put("pref_m10r_white_balance", c.white510);
        if (c.colour519 != null) settings.put(LENS_SWITCH, c.colour519);
        if (c.estimate525) settings.put(M9GoldenRenderTest.ESTIMATE_SWITCH_525, "1");
        if (c.speckle515 != null) settings.put("pref_colour_speckle515", c.speckle515);
        if (c.dim545) settings.put(M9GoldenRenderTest.CORNERS_545, M9GoldenRenderTest.switch545());
        ProfileCapture.Snapshot snapshot = new ProfileCapture.Snapshot(RenderProfile.M10R, settings);
        if (c.auto449) {
            snapshot = com.particlesdevs.photoncamera.m10r.M10RAutoWhite449.freeze(snapshot,session,owner,"0");
            when(request.getTag()).thenReturn(snapshot);
        }
        ProfileCapture.bind(request, snapshot);

        if (c.wanted528 > 0) settle528(c, raw, chars, result);
        M10RNativeRenderer.Result r = M10RNativeRenderer.render(frame, chars, result, request, c.rotation);
        assertTrue(c.name + ": no picture", r.bitmap != null);
        sharedLook499(c, r.dngLook);
        rawOnly506(c, frame, chars, result, request, r.bitmap);
        // M10RRUNS490: Java can write the rows too, so a native write that never runs would go unnoticed.
        JSONObject writes = r.diagnostics.getJSONObject("nativeRuns490");
        assertTrue(c.name + ": rows not written natively " + writes,
                writes.getInt("bandsWrittenNatively") > 0 && writes.getInt("bandsWrittenByJava") == 0);
        if (c.white510 == null && c.auto449 && !manual && c.width == W && c.reportedNeutral == null)
            com.particlesdevs.photoncamera.m10r.M10RAutoWhite449Test.checkPreview(chars,result,v,r.diagnostics);
        JSONObject decision = r.diagnostics.optJSONObject("m10rPhotoWhiteBalance");
        String white = "none";
        if (decision != null) {
            String status = decision.optString("status", "none");
            JSONObject guard = decision.optJSONObject("tintGuard160");
            if (decision.has("leicaWhite510")) white = status + "/leica/"
                    + decision.getJSONObject("leicaWhite510").getJSONArray("renderedGainsRGB");
            else if (status.equals("APPLIED")) white = status + (guard != null && guard.optBoolean("applied") ? "/tintGuard" : "/unguarded");
            else white = status + "/" + decision.optString("authority", "none") + "/" + decision.optString("reason", "none");
        }
        lastResult = result;
        lastValues = v;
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

    private static final Map<String, double[][]> PATCHES506 = new TreeMap<>();

    /**
     * M10RSKINLOOK506: a RAW saved without a JPEG carries a small preview, drawn by itself. It is a rougher picture
     * than the photo, but the look has to change its colours by as much.
     */
    private static void rawOnly506(Case c, ImageFrame frame, CameraCharacteristics chars, CaptureResult result,
            CaptureRequest request, Bitmap photo) throws Exception {
        if (c.name.equals("m10r/white510")) { // WHITE510: the chosen white, not Auto's, is in that preview too.
            double[][] full = M9GoldenRenderTest.patchMeans(photo);
            Bitmap small = com.particlesdevs.photoncamera.m10r.M10RSkinRoutes506.rawOnlyPreview(frame, chars, result, request, true);
            double apart = M9GoldenRenderTest.maxPatchDifference(full, M9GoldenRenderTest.patchMeans(small));
            small.recycle();
            System.out.println(REVISION + String.format(Locale.ROOT, " white510 %s RAW-only preview within %.2f of the photo", c.white510, apart));
            assertTrue(c.white510 + ": RAW-only preview is off by " + apart, apart < RAW_ONLY_TOLERANCE_510);
            return;
        }
        boolean on = c.name.equals("m10r/skin506-patches");
        if (!on && !c.name.equals("m10r/patches") || PATCHES506.containsKey("photo " + on)) return;
        PATCHES506.put("photo " + on, M9GoldenRenderTest.patchMeans(photo));
        Bitmap small = com.particlesdevs.photoncamera.m10r.M10RSkinRoutes506.rawOnlyPreview(frame, chars, result, request, on);
        PATCHES506.put("preview " + on, M9GoldenRenderTest.patchMeans(small));
        small.recycle();
        if (!on) return;
        double most = 0, apart = 0;
        for (int p = 0; p < 24; p++) for (int k = 0; k < 3; k++) {
            double inPhoto = PATCHES506.get("photo true")[p][k] - PATCHES506.get("photo false")[p][k];
            double inPreview = PATCHES506.get("preview true")[p][k] - PATCHES506.get("preview false")[p][k];
            most = Math.max(most, Math.abs(inPhoto));
            apart = Math.max(apart, Math.abs(inPhoto - inPreview));
        }
        System.out.println(REVISION + String.format(Locale.ROOT,
                " the skin look changes a patch by up to %.2f in the photo; the RAW-only preview's change is within %.2f", most, apart));
        assertTrue("the look hardly shows: " + most, most > 5);
        assertTrue("RAW-only preview: the look's change is off by " + apart, apart < most / 5);
    }

    static Rational rational(float x) {
        return new Rational(Math.round(x * 10000), 10000);
    }

    /** LENS517: the same, but its maker wrote down matrices whose rows are off by these factors. */
    static CameraCharacteristics characteristics(int w, int h, double[] error) {
        CameraCharacteristics base = characteristics(w, h);
        double[][] rows = {M9GoldenRenderTest.CM1.clone(), M9GoldenRenderTest.CM2.clone()};
        for (double[] m : rows) for (int k = 0; k < 9; k++) m[k] *= error[k / 3];
        var one = M9GoldenRenderTest.transform(rows[0]);
        var two = M9GoldenRenderTest.transform(rows[1]);
        CameraCharacteristics chars = mock(CameraCharacteristics.class);
        when(chars.get(any())).thenAnswer(inv -> {
            Object key = inv.getArgument(0);
            if (CameraCharacteristics.SENSOR_COLOR_TRANSFORM1.equals(key)) return one;
            if (CameraCharacteristics.SENSOR_COLOR_TRANSFORM2.equals(key)) return two;
            return base.get((CameraCharacteristics.Key<?>) key);
        });
        return chars;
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
