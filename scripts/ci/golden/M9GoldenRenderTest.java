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
import android.graphics.Rect;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.params.ColorSpaceTransform;
import android.hardware.camera2.params.LensShadingMap;
import android.util.Rational;
import android.util.Size;

import com.particlesdevs.photoncamera.app.PhotonCamera;
import com.particlesdevs.photoncamera.settings.PreferenceKeys;
import com.particlesdevs.photoncamera.settings.SettingsManager;

import org.json.JSONObject;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;

import java.io.File;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import java.util.TreeSet;

/**
 * M9GOLDENRENDER382: golden-image check for the M9 colour and Monochrom looks.
 *
 * <p>Deterministic synthetic RAW scenes go through each renderer's production still core
 * ({@code renderNativeSourceProduction1P}, the call the capture path makes) with the real native
 * colour libraries and OpenCV built for the host. The SHA-256 of every output pixel is compared
 * with pinned values, so any change to how either camera renders shows up bit for bit.
 *
 * <p>LARGERAW382: each camera also renders the colour chart from a 50 MP (8192 x 6144) RAW, the
 * full-resolution readout, and its patches must match the 12.5 MP render's in colour and tone.
 * FULLRES387: the 50 MP RAW renders the same again when the camera describes its sensor at
 * 4096 x 3072, as the Xiaomi 15 Ultra does with the module that unlocks the 50 MP stream.
 * DARKSAVE388: both cameras finish a dark room whose RAW median sits on the black level.
 *
 * <p>Runs only when {@code M9_GOLDEN_NATIVES} names a directory that is also on
 * {@code LD_LIBRARY_PATH} with libm9color.so, libmonocolor.so, libm9sharpness.so and
 * libopencv_java4.so
 * (scripts/ci/golden/build_natives.sh). {@code M9_GOLDEN_EXPECTED} is the pinned JSON to
 * compare with; {@code M9_GOLDEN_RECORD} is where to write the hashes this run produced.
 */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, application = Application.class)
public class M9GoldenRenderTest {
    static final String REVISION = "M9GOLDENRENDER382";
    static final int W = 4096, H = 3072;
    /** The 50 MP full-resolution readout. */
    static final int W50 = 8192, H50 = 6144;
    /** Largest difference, in 8-bit code values, allowed between a patch's mean colour at 50 MP and at 12.5 MP. */
    static final double PATCH_TOLERANCE_50MP = 1.0;
    /** ISOPUSH390: a pushed chart matches the chart delivered as requested within 1 code value. */
    static final double PATCH_TOLERANCE_PUSH = 1.0;
    static final int PUSH_ISO = 200;
    static final int BLACK = 64, WHITE = 1023;
    static final int RGGB = 0;
    static final float[] NEUTRAL = {0.52f, 1.0f, 0.61f};

    // Frozen Xiaomi 15 Ultra main-camera characterization (M9R35Renderer TARGETINPUT15_*).
    static final double[] CAL = {1.03125, 0, 0, 0, 1, 0, 0, 0, 1.015625};
    static final double[] CM1 = {0.8359375, -0.171875, -0.1328125, -0.46875, 1.3984375, 0.046875,
            -0.0859375, 0.3359375, 0.40625};
    static final double[] CM2 = {1.28125, -0.484375, -0.2265625, -0.5859375, 1.59375, 0.140625,
            -0.046875, 0.1796875, 0.703125};
    static final double[] FM = {0.63496098, 0.10974634, 0.21949268, 0.21875, 0.7578125, 0.0234375,
            -0.03891038, -0.45136038, 1.31517075};

    /** One render case: a scene, a camera and the capture conditions. */
    static final class Case {
        final String name, renderer, scene;
        final int rotation;
        final double zoom;
        final boolean plan;
        final int width, height;
        Case(String name, String renderer, String scene, int rotation, double zoom) {
            this(name, renderer, scene, rotation, zoom, false);
        }
        Case(String name, String renderer, String scene, int rotation, double zoom, boolean plan) {
            this(name, renderer, scene, rotation, zoom, plan, W, H);
        }
        Case(String name, String renderer, String scene, int rotation, double zoom, boolean plan, int width, int height) {
            this.name = name; this.renderer = renderer; this.scene = scene;
            this.rotation = rotation; this.zoom = zoom; this.plan = plan;
            this.width = width; this.height = height;
        }
        /** MONOFILTER511: the colour filter a Monochrom photo is taken with, frozen with the photo's settings. */
        String filter;
        Case filter(String name) { filter = name; return this; }
        /** The white an M9 photo is taken on; null for Auto. */
        String white;
        Case white(String name) { white = name; return this; }
        /**
         * M9PHONECOLOUR521 switched on: the light on this camera's lens, taken as the measured one of
         * M10RPHONECOLOUR519; null for a lens nobody measured, on which the switch does nothing.
         */
        float[] light521;
        Case light521(float... white) { light521 = white; return this; }
        /** M9TRUEDEFAULT523: the switch left alone, as on a new installation. */
        boolean untouched523;
        Case untouched523() { untouched523 = true; return this; }
        /** That light, but on a lens nobody measured. */
        boolean otherLens523;
        Case otherLens523() { otherLens523 = true; return this; }
        /** LENSCOLOUR525: on such a lens, the estimate is switched on, and the phone reports the colours of its own JPEGs. */
        boolean estimate525;
        Case estimate525() { otherLens523 = estimate525 = true; return this; }
        /** LENSMATCH526: taken with a second lens that sees colours differently, and that its owner has matched to this one. */
        boolean matched526;
        Case matched526() { light521(NEUTRAL); otherLens523 = matched526 = true; return this; }
        /** LENSEVEN527: the second lens's automatic white is off as well. */
        boolean ownWhite527;
        Case ownWhite527() { matched526(); ownWhite527 = true; return this; }
        /** EVENCOLOUR538: on the measured lens, and the scene has put a tint into the phone's lens shading map. */
        boolean tinted538;
        Case tinted538() { tinted538 = true; return this; }
        /** EVENCORNERS545: in dim light, for which the phone brightens the corners less than the lens needs, and with "Even out dark corners" on. */
        boolean dim545;
        Case dim545() { dim545 = true; return this; }
        /** M9PLUS551: taken with the M9+ and this range. */
        String range551;
        Case range551(String name) { range551 = name; return this; }
        /** Its white fine-tuned: steps warmer and pinker. */
        int[] shift551;
        Case shift551(int warmer, int pinker) { shift551 = new int[] {warmer, pinker}; return this; }
        /** Settings a Monochrom photo is taken with, frozen with it in the same way. */
        Map<String, Object> settings = Collections.emptyMap();
        Case settings(Map<String, Object> values) { settings = values; return this; }
    }

    static final String COLOUR = "com.particlesdevs.photoncamera.m9.render.M9R35Renderer";
    static final String MONO = "com.particlesdevs.photoncamera.monochrom.render.M9R35Renderer";

    static List<Case> cases() {
        List<Case> out = new ArrayList<>();
        for (String scene : new String[] {"patches", "ramp", "lowlight", "highcontrast", "midtones"}) {
            out.add(new Case("m9/" + scene, COLOUR, scene, 0, 1.0));
            out.add(new Case("monochrom/" + scene, MONO, scene, 0, 1.0));
        }
        out.add(new Case("m9/patches-portrait", COLOUR, "patches", 90, 1.0));
        out.add(new Case("m9/patches-zoom2", COLOUR, "patches", 0, 2.0));
        out.add(new Case("monochrom/patches-zoom2", MONO, "patches", 0, 2.0));
        // Automatic modes carry an M9 exposure plan. Up to 4.11 the colour core metered to its
        // intent; from 4.12 the plan sets the exposure and the photo is rendered as exposed.
        // In a scene without highlights the meter, not the highlight guard, sets the exposure.
        out.add(new Case("m9/midtones-plan", COLOUR, "midtones", 0, 1.0, true));
        // LARGERAW382: the 50 MP readout through the same production cores.
        out.add(new Case("m9/patches-50mp", COLOUR, "patches", 0, 1.0, false, W50, H50));
        out.add(new Case("monochrom/patches-50mp", MONO, "patches", 0, 1.0, false, W50, H50));
        if (presets518()) {
            for (String white : WHITES_518) out.add(new Case("m9/white-" + white.toLowerCase(java.util.Locale.ROOT), COLOUR, "patches", 0, 1.0).white(white));
            out.add(new Case("m9/white-tungsten-sun", COLOUR, "highcontrast", 0, 1.0).white("TUNGSTEN"));
        }
        if (phoneColour521()) {
            // This harness's light lies between lamps and daylight, so both halves of the step take part.
            out.add(new Case("m9/colour521-patches", COLOUR, "patches", 0, 1.0).light521(NEUTRAL));
            out.add(new Case("m9/colour521-highcontrast", COLOUR, "highcontrast", 0, 1.0).light521(NEUTRAL));
            out.add(new Case("m9/colour521-daylight", COLOUR, "patches", 0, 1.0).light521(DAY_521));
            out.add(new Case("m9/colour521-lamp", COLOUR, "patches", 0, 1.0).light521(LAMP_521));
            out.add(new Case("m9/colour521-lamp-tungsten", COLOUR, "patches", 0, 1.0).light521(LAMP_521).white("TUNGSTEN"));
            out.add(new Case("m9/colour521-patches-50mp", COLOUR, "patches", 0, 1.0, false, W50, H50).light521(NEUTRAL));
        }
        if (defaults523()) {
            out.add(new Case("m9/default523-other-lens", COLOUR, "patches", 0, 1.0).light521(LAMP_521).otherLens523().untouched523());
            out.add(new Case("m9/default523-patches", COLOUR, "patches", 0, 1.0).light521(NEUTRAL).untouched523());
            out.add(new Case("m9/default523-daylight", COLOUR, "patches", 0, 1.0).light521(DAY_521).untouched523());
            out.add(new Case("m9/default523-lamp", COLOUR, "patches", 0, 1.0).light521(LAMP_521).untouched523());
        }
        if (lensColour525()) {
            // One correction for all modes: Monochrom has it too, and there is an estimate for lenses nobody measured.
            out.add(new Case("m9/estimate525", COLOUR, "patches", 0, 1.0).light521(NEUTRAL).estimate525());
            out.add(new Case("monochrom/colour525-patches", MONO, "patches", 0, 1.0).light521(NEUTRAL));
            out.add(new Case("monochrom/colour525-highcontrast", MONO, "highcontrast", 0, 1.0).light521(NEUTRAL));
            out.add(new Case("monochrom/colour525-daylight", MONO, "patches", 0, 1.0).light521(DAY_521));
            out.add(new Case("monochrom/colour525-daylight-filter-red", MONO, "patches", 0, 1.0).light521(DAY_521).filter("RED"));
            out.add(new Case("monochrom/colour525-lamp", MONO, "patches", 0, 1.0).light521(LAMP_521));
            out.add(new Case("monochrom/colour525-patches-50mp", MONO, "patches", 0, 1.0, false, W50, H50).light521(NEUTRAL));
            out.add(new Case("monochrom/estimate525", MONO, "patches", 0, 1.0).light521(NEUTRAL).estimate525());
        }
        if (lensMatch526()) {
            out.add(new Case("m9/match526", COLOUR, "patches", 0, 1.0).matched526());
            out.add(new Case("m9/match526-white-tungsten", COLOUR, "patches", 0, 1.0).matched526().white("TUNGSTEN"));
            out.add(new Case("monochrom/match526", MONO, "patches", 0, 1.0).matched526());
            out.add(new Case("monochrom/match526-filter-red", MONO, "patches", 0, 1.0).matched526().filter("RED"));
            if (lensEven527()) {
                out.add(new Case("m9/even527", COLOUR, "patches", 0, 1.0).ownWhite527());
                out.add(new Case("m9/even527-white-tungsten", COLOUR, "patches", 0, 1.0).ownWhite527().white("TUNGSTEN"));
                out.add(new Case("monochrom/even527-filter-red", MONO, "patches", 0, 1.0).ownWhite527().filter("RED"));
            }
        }
        if (evenColour538()) {
            out.add(new Case("m9/shade538", COLOUR, "patches", 0, 1.0).tinted538());
            out.add(new Case("monochrom/shade538", MONO, "patches", 0, 1.0).tinted538());
            out.add(new Case("monochrom/shade538-filter-red", MONO, "patches", 0, 1.0).tinted538().filter("RED"));
        }
        if (evenCorners545()) {
            out.add(new Case("m9/corners545", COLOUR, "patches", 0, 1.0).dim545());
            out.add(new Case("monochrom/corners545", MONO, "patches", 0, 1.0).dim545());
        }
        if (plus551()) {
            for (String range : new String[] {"OFF", "STANDARD", "STRONG"})
                out.add(new Case("m9plus/highcontrast-" + range.toLowerCase(java.util.Locale.ROOT), COLOUR, "highcontrast", 0, 1.0).range551(range));
            out.add(new Case("m9plus/lowlight-strong", COLOUR, "lowlight", 0, 1.0).range551("STRONG"));
            out.add(new Case("m9plus/patches-strong", COLOUR, "patches", 0, 1.0).range551("STRONG"));
            out.add(new Case("m9plus/patches-strong-50mp", COLOUR, "patches", 0, 1.0, false, W50, H50).range551("STRONG"));
            out.add(new Case("m9plus/patches-portrait", COLOUR, "patches", 90, 1.0).range551("STANDARD"));
            out.add(new Case("m9plus/warmer", COLOUR, "patches", 0, 1.0).range551("OFF").shift551(6, 0));
            out.add(new Case("m9plus/greener", COLOUR, "patches", 0, 1.0).range551("OFF").shift551(0, -6));
        }
        if (colourFilters511()) {
            for (String filter : FILTERS_511)
                out.add(new Case("monochrom/filter-" + filter.toLowerCase(java.util.Locale.ROOT), MONO, "patches", 0, 1.0).filter(filter));
            out.add(new Case("monochrom/filter-red-sun", MONO, "highcontrast", 0, 1.0).filter("RED"));
        }
        return out;
    }

    /** What the measured lens reports as white in daylight and under a 2700 K household lamp. */
    static final float[] DAY_521 = {0.3809f, 1.0f, 0.5577f}, LAMP_521 = {0.62305f, 1.0f, 0.31934f};
    static final double[] LENS_521 = {0.2499, -0.0654, -0.1110, -0.0706, 0.1413, -0.0260};

    /** 5.21 and later: a measured lens's own colour error is taken out of M9 mode (patches/m9phonecolour521). */
    private static boolean phoneColour521() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.render.M9PhoneColour521");
            return true;
        } catch (ClassNotFoundException before521) {
            return false;
        }
    }

    /**
     * 5.23 and later: the lens's colours are corrected and the Tungsten guard is off unless somebody says otherwise (patches/m9truedefault523).
     * From 5.24 there is no guard (patches/m9noguard524).
     */
    private static boolean defaults523() {
        try {
            Field f = Class.forName("com.particlesdevs.photoncamera.m9.render.M9TungstenGuardSettings").getDeclaredField("DEFAULT");
            f.setAccessible(true);
            return !f.getBoolean(null);
        } catch (ClassNotFoundException since524) {
            return phoneColour521();
        } catch (ReflectiveOperationException before523) {
            return false;
        }
    }

    /** A new installation takes the photo that the switch gives when it is on, in every light. */
    private static void defaults523(Map<String, String> actual) {
        for (String light : new String[] {"patches", "daylight", "lamp"})
            assertEquals("a new installation, " + light, actual.get("m9/colour521-" + light), actual.get("m9/default523-" + light));
        assertNotEquals("the lamp is read through the measured lens", actual.get("m9/default523-other-lens"), actual.get("m9/default523-lamp"));
        assertNotEquals("the lens's colours are corrected", actual.get("m9/patches"), actual.get("m9/default523-patches"));
    }

    /** The lens counts as the measured one while a photo is rendered. */
    private static AutoCloseable lens521() throws Exception {
        Class<?> numbers = Class.forName("com.particlesdevs.photoncamera.m10r.M10RPhoneColour519");
        Class<?> reading = Class.forName("com.particlesdevs.photoncamera.m10r.M10RLensReading518");
        Method measured = numbers.getMethod("measured", CameraCharacteristics.class);
        Method scales = reading.getMethod("lampAndDaylight", CameraCharacteristics.class);
        org.mockito.MockedStatic<?> a = org.mockito.Mockito.mockStatic(numbers, org.mockito.Mockito.CALLS_REAL_METHODS);
        org.mockito.MockedStatic<?> b = org.mockito.Mockito.mockStatic(reading, org.mockito.Mockito.CALLS_REAL_METHODS);
        a.when(() -> measured.invoke(null, (Object) any())).thenReturn(LENS_521);
        b.when(() -> scales.invoke(null, (Object) any())).thenReturn(new double[][] {{1.30, 1, 1.18546551184976}, {1.55, 1, 1.18546551184976}});
        return () -> { b.close(); a.close(); };
    }

    /** This test has no lens registry, and without one the app takes no estimate. Here it has one, and the lens is not in it. */
    private static AutoCloseable unknownLens525() throws Exception {
        Class<?> numbers = Class.forName("com.particlesdevs.photoncamera.m10r.M10RPhoneColour519");
        Method known = numbers.getMethod("known", CameraCharacteristics.class);
        org.mockito.MockedStatic<?> lens = org.mockito.Mockito.mockStatic(numbers, org.mockito.Mockito.CALLS_REAL_METHODS);
        lens.when(() -> known.invoke(null, (Object) any())).thenReturn(false);
        return lens::close;
    }

    /** 5.27 and later: a match also evens out the automatic white (patches/lenseven527). */
    static boolean lensEven527() {
        try {
            Class.forName("com.particlesdevs.photoncamera.lens.LensEven527");
            return true;
        } catch (ClassNotFoundException before527) {
            return false;
        }
    }
    /** How far the second lens's automatic white is off, red and blue: about 230 K and a little green. */
    static final float[] OWN_WHITE_527 = {.95f, 1.04f};
    static float[] says527(boolean off, float[] white) {
        return off ? new float[] {white[0] * OWN_WHITE_527[0], 1, white[2] * OWN_WHITE_527[1]} : white;
    }
    /** Automatic white as the app takes it for a photo. */
    private static float[] auto527(CameraCharacteristics chars, CaptureResult result) {
        android.util.Rational[] n = com.particlesdevs.photoncamera.m9.M9WhiteBalance.AUTO.neutral(chars, result);
        return new float[] {n[0].floatValue(), n[1].floatValue(), n[2].floatValue()};
    }
    /** 5.38 and later: what a scene adds to the colours of the phone's lens shading map is taken out (patches/evencolour538). */
    static boolean evenColour538() {
        try {
            Class.forName("com.particlesdevs.photoncamera.lens.LensShade538");
            return true;
        } catch (ClassNotFoundException before538) {
            return false;
        }
    }
    /** What the scene adds, {red, blue} as natural logarithms: the middle warmer by 5 % than the edges, as in a photo of a kitchen. */
    private static double tint538(int x, int y, int colour) {
        double nx = 2.0 * x / (SHADING_COLS - 1) - 1, ny = 2.0 * y / (SHADING_ROWS - 1) - 1, mean = 0;
        for (int i = 0; i < SHADING_COLS; i++) mean += Math.pow(2.0 * i / (SHADING_COLS - 1) - 1, 2) / SHADING_COLS;
        for (int i = 0; i < SHADING_ROWS; i++) mean += Math.pow(2.0 * i / (SHADING_ROWS - 1) - 1, 2) / SHADING_ROWS;
        return (colour == 0 ? 0.035 : -0.035) * (mean - nx * nx - ny * ny);
    }
    /** How the tinted map is used: null as the app does; false for a map without the tint; true for a tint the app knows nothing of. */
    static Boolean plain538;
    /** A phone gives no gain under 1, hence all of them a tenth higher than {@link #shadingMap}. */
    static LensShadingMap shade538() throws Exception {
        boolean tinted = !Boolean.FALSE.equals(plain538);
        float[] g = new float[SHADING_ROWS * SHADING_COLS * 4];
        shadingMap().copyGainFactors(g, 0);
        for (int i = 0; i < g.length; i++) {
            int place = i / 4, c = i % 4;
            g[i] *= 1.1f * (tinted && c % 3 == 0 ? (float) Math.exp(tint538(place % SHADING_COLS, place / SHADING_COLS, c)) : 1);
        }
        Constructor<LensShadingMap> k = LensShadingMap.class.getDeclaredConstructor(float[].class, int.class, int.class);
        k.setAccessible(true);
        return k.newInstance(g, SHADING_ROWS, SHADING_COLS);
    }
    static CaptureResult withShade538(CaptureResult photo) throws Exception { return withShade(photo, shade538()); }
    private static CaptureResult withShade(CaptureResult photo, LensShadingMap map) {
        CaptureResult result = mock(CaptureResult.class);
        when(result.get(any())).thenAnswer(inv -> inv.getArgument(0) == CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP ? map : photo.get((CaptureResult.Key<?>) inv.getArgument(0)));
        return result;
    }
    /** The registry knows this lens's usual map, which is {@link #shadingMap}'s. */
    static AutoCloseable usual538() throws Exception {
        Method forget = Class.forName("com.particlesdevs.photoncamera.lens.LensShade538").getDeclaredMethod("forget");
        forget.setAccessible(true);
        forget.invoke(null); // Photos of one time are one photo to the app.
        JSONObject entry = new JSONObject();
        if (!Boolean.TRUE.equals(plain538)) {
            int n = SHADING_ROWS * SHADING_COLS;
            float[] g = new float[4 * n];
            shadingMap().copyGainFactors(g, 0);
            JSONObject usual = new JSONObject().put("columns", SHADING_COLS).put("rows", SHADING_ROWS).put("photos", 36);
            for (int c = 0; c < 4; c += 3) {
                double mean = 0;
                double[] v = new double[n];
                for (int i = 0; i < n; i++) mean += (v[i] = Math.log(g[4 * i + c] / g[4 * i + 1])) / n;
                org.json.JSONArray a = new org.json.JSONArray();
                for (double x : v) a.put(Math.round(1000 * (x - mean)));
                usual.put(c == 0 ? "red" : "blue", a);
            }
            entry.put("usualShade538", usual);
        }
        Class<?> reading = Class.forName("com.particlesdevs.photoncamera.m10r.M10RLensReading518");
        Method known = reading.getMethod("entry", CameraCharacteristics.class);
        org.mockito.MockedStatic<?> lens = org.mockito.Mockito.mockStatic(reading, org.mockito.Mockito.CALLS_REAL_METHODS);
        lens.when(() -> known.invoke(null, (Object) any())).thenReturn(entry);
        return lens::close;
    }
    /** The photo says what was done. */
    static void told538(String name, JSONObject notes) throws Exception {
        if (plain538 == null) assertEquals(name, "MEASURED_LENS", notes.getJSONObject("evenColour538").getString("state"));
    }
    /** What is left of the tint. .85 of it is to go, and the registry holds thousandths. */
    static void even538(String name, double[][] now, double[][] even, double[][] tinted) {
        double before = maxPatchDifference(even, tinted), after = maxPatchDifference(even, now);
        System.out.println(REVISION + " " + name + String.format(java.util.Locale.ROOT,
                ": largest patch difference from a photo without the tint %.2f code values, %.2f as the phone gave it", after, before));
        // The chart has to show the tint at all. In a grey photo without a filter more red and less blue nearly make up for each other.
        double seen = name.equals("monochrom/shade538") ? 0.7 : 1.5;
        assertTrue(name + ": " + before + " to " + after, before > seen && after < 0.35 * before);
    }
    private static void evenColour538(Map<String, double[][]> means) throws Exception {
        for (Case c : cases()) {
            if (!c.tinted538) continue;
            double[][][] other = new double[2][][];
            for (int i = 0; i < 2; i++) {
                plain538 = i == 1;
                try {
                    Bitmap b = render(c, scene(c.scene, -1, c.width, c.height));
                    other[i] = patchMeans(b);
                    b.recycle();
                } finally {
                    plain538 = null;
                }
            }
            even538(c.name, means.get(c.name), other[0], other[1]);
        }
    }
    /** 5.51 and later: the M9+ is the M9 with a range and a fine-tuned white (patches/m9plus551). */
    static boolean plus551() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.M9Plus551");
            return true;
        } catch (ClassNotFoundException before551) {
            return false;
        }
    }
    @SuppressWarnings({"unchecked", "rawtypes"})
    private static AutoCloseable range551(String name) throws Exception {
        Field slot = Class.forName(COLOUR).getDeclaredField("RANGE_551"), done = Class.forName(COLOUR).getDeclaredField("DONE_551");
        slot.setAccessible(true);
        done.setAccessible(true);
        ThreadLocal<Object> range = (ThreadLocal<Object>) slot.get(null), used = (ThreadLocal<Object>) done.get(null);
        range.set(Enum.valueOf((Class) Class.forName("com.particlesdevs.photoncamera.m9.M9Plus551$Range"), name));
        return () -> { range.remove(); used.remove(); };
    }
    private static org.mockito.MockedStatic<?> shift551(int[] steps) throws Exception {
        Class<?> shift = Class.forName("com.particlesdevs.photoncamera.m9.M9WhiteShift551"), white = com.particlesdevs.photoncamera.m9.M9WhiteBalance.class;
        Object moved = white.getMethod("withShift551", shift).invoke(com.particlesdevs.photoncamera.m9.M9WhiteBalance.AUTO,
                shift.getMethod("of", int.class, int.class).invoke(null, steps[0], steps[1]));
        org.mockito.MockedStatic<com.particlesdevs.photoncamera.processing.render.M9CaptureParameters> capture =
                org.mockito.Mockito.mockStatic(com.particlesdevs.photoncamera.processing.render.M9CaptureParameters.class,
                        org.mockito.Mockito.CALLS_REAL_METHODS);
        capture.when(com.particlesdevs.photoncamera.processing.render.M9CaptureParameters::whiteBalance)
                .thenReturn((com.particlesdevs.photoncamera.m9.M9WhiteBalance) moved);
        return capture;
    }
    private static void plus551(Map<String, String> actual, Map<String, double[][]> means) throws Exception {
        assertEquals("without its range the M9+ is the M9", actual.get("m9/highcontrast"), actual.get("m9plus/highcontrast-off"));
        for (String range : new String[] {"standard", "strong"})
            assertNotEquals(range, actual.get("m9/highcontrast"), actual.get("m9plus/highcontrast-" + range));
        // The chart is lit evenly: its dark patches rise, its white stays white, and a grey stays grey.
        double[][] m9 = means.get("m9/patches"), strong = means.get("m9plus/patches-strong");
        for (int p = 18; p < 24; p++) {
            System.out.println(REVISION + " m9plus grey " + p + String.format(java.util.Locale.ROOT, ": %.1f %.1f %.1f, M9 %.1f %.1f %.1f",
                    strong[p][0], strong[p][1], strong[p][2], m9[p][0], m9[p][1], m9[p][2]));
            assertTrue("grey " + p, strong[p][1] > m9[p][1] - 6);
            for (int k = 0; k < 3; k += 2)
                assertEquals("grey " + p + " got a colour", m9[p][k] - m9[p][1], strong[p][k] - strong[p][1], 3);
        }
        double worst = maxPatchDifference(strong, means.get("m9plus/patches-strong-50mp"));
        System.out.println(REVISION + " m9plus 50 MP vs 12.5 MP largest patch difference " + String.format(java.util.Locale.ROOT, "%.3f", worst));
        assertTrue("50 MP chart with the range differs by " + worst, worst <= PATCH_TOLERANCE_50MP);
        // Steps of white balance: six warmer and six greener, seen on a middle grey.
        double[] grey = m9[21], warm = means.get("m9plus/warmer")[21], green = means.get("m9plus/greener")[21];
        System.out.println(REVISION + String.format(java.util.Locale.ROOT, " m9plus grey %.1f %.1f %.1f, warmer %.1f %.1f %.1f, greener %.1f %.1f %.1f",
                grey[0], grey[1], grey[2], warm[0], warm[1], warm[2], green[0], green[1], green[2]));
        assertTrue("not warmer", warm[0] - warm[2] > grey[0] - grey[2] + 5);
        assertTrue("not greener", green[1] - (green[0] + green[2]) / 2 > grey[1] - (grey[0] + grey[2]) / 2 + 3);
        // A photo taken a third as bright as planned and made up for afterwards is the planned one, with its range.
        for (String range : new String[] {"OFF", "STRONG"}) {
            Case c = new Case("m9plus/held-back", COLOUR, "patches", 0, 1.0).range551(range);
            Bitmap planned = render(c, scene("patches", -1, W, H), characteristics(W, H), captureResult(PUSH_ISO * 3));
            double[][] plannedMeans = patchMeans(planned);
            planned.recycle();
            Bitmap held = renderPushed(c, thirdOfTheSignal(scene("patches", -1, W, H)), com.particlesdevs.photoncamera.processing.RawSensitivityPush
                    .of(0, 0, PUSH_ISO * 3, PUSH_ISO));
            double apart = maxPatchDifference(plannedMeans, patchMeans(held));
            held.recycle();
            System.out.println(REVISION + " m9plus " + range + String.format(java.util.Locale.ROOT, " held back and returned: largest patch difference %.3f", apart));
            assertTrue(range + ": returned brightness differs by " + apart, apart <= PATCH_TOLERANCE_PUSH);
        }
    }

    /** 5.45 and later: a switch makes a photo's corners as bright as its middle (patches/evencorners545). */
    static boolean evenCorners545() {
        try {
            Class.forName("com.particlesdevs.photoncamera.lens.LensCorners545");
            return true;
        } catch (ClassNotFoundException before545) {
            return false;
        }
    }
    static final String CORNERS_545 = "pref_even_corners545";
    /** What the phone sends and how it is used: null for the case itself; false for the same photo with the switch off; true for bright light with it on. */
    static Boolean bright545;
    /** The map this lens needs, or, in dim light, a weaker copy of it, as phones make it. */
    static LensShadingMap shade545() throws Exception {
        float[] g = new float[SHADING_ROWS * SHADING_COLS * 4];
        shadingMap().copyGainFactors(g, 0);
        for (int i = 0; i < g.length / 4; i++) {
            double needs = g[4 * i + 1], by = Boolean.TRUE.equals(bright545) ? 1 : (1 + .4 * (needs - 1)) / needs;
            for (int c = 0; c < 4; c++) g[4 * i + c] *= (float) (1.1 * by);
        }
        Constructor<LensShadingMap> k = LensShadingMap.class.getDeclaredConstructor(float[].class, int.class, int.class);
        k.setAccessible(true);
        return k.newInstance(g, SHADING_ROWS, SHADING_COLS);
    }
    /** The registry knows what this lens needs. */
    static AutoCloseable known545() throws Exception {
        Method forget = Class.forName("com.particlesdevs.photoncamera.lens.LensShade538").getDeclaredMethod("forget");
        forget.setAccessible(true);
        forget.invoke(null); // Photos of one time are one photo to the app.
        float[] g = new float[SHADING_ROWS * SHADING_COLS * 4];
        shadingMap().copyGainFactors(g, 0);
        org.json.JSONArray more = new org.json.JSONArray();
        for (int i = 0; i < g.length / 4; i++) more.put(Math.round(1000 * Math.log(g[4 * i + 1])));
        JSONObject entry = new JSONObject().put("fullShade545", new org.json.JSONArray().put(new JSONObject()
                .put("light", 0).put("columns", SHADING_COLS).put("rows", SHADING_ROWS).put("photos", 10).put("more", more)));
        Class<?> reading = Class.forName("com.particlesdevs.photoncamera.m10r.M10RLensReading518");
        Method known = reading.getMethod("entry", CameraCharacteristics.class);
        org.mockito.MockedStatic<?> lens = org.mockito.Mockito.mockStatic(reading, org.mockito.Mockito.CALLS_REAL_METHODS);
        lens.when(() -> known.invoke(null, (Object) any())).thenReturn(entry);
        return lens::close;
    }
    static String switch545() { return Boolean.FALSE.equals(bright545) ? "0" : "1"; }
    /** The photo says what was done. */
    static void told545(String name, JSONObject notes) throws Exception {
        assertEquals(name, bright545 == null ? "EVENED" : bright545 ? "FULL_ALREADY" : "OFF",
                notes.getJSONObject("evenColour538").getJSONObject("evenCorners545").getString("state"));
    }
    /** The photo in dim light is the one of bright light, and without the switch it is not. */
    static void even545(String name, double[][] now, double[][] off, double[][] bright) {
        double before = maxPatchDifference(bright, off), after = maxPatchDifference(bright, now);
        System.out.println(REVISION + " " + name + String.format(java.util.Locale.ROOT,
                ": largest patch difference from a photo in bright light %.2f code values, %.2f with the switch off", after, before));
        assertTrue(name + ": " + before + " to " + after, before > 10 && after < 1);
    }
    private static void evenCorners545(Map<String, double[][]> means) throws Exception {
        for (Case c : cases()) {
            if (!c.dim545) continue;
            double[][][] other = new double[2][][];
            for (int i = 0; i < 2; i++) {
                bright545 = i == 1;
                try {
                    Bitmap b = render(c, scene(c.scene, -1, c.width, c.height));
                    other[i] = patchMeans(b);
                    b.recycle();
                } finally {
                    bright545 = null;
                }
            }
            even545(c.name, means.get(c.name), other[0], other[1]);
        }
    }
    /** 5.26 and later: a lens can be matched to another one (patches/lensmatch526). */
    static boolean lensMatch526() {
        try {
            Class.forName("com.particlesdevs.photoncamera.lens.LensMatch526");
            return true;
        } catch (ClassNotFoundException before526) {
            return false;
        }
    }
    /** What the second lens's red, green and blue hold of this one's, and how far its maker's matrices (CM1 and CM2) are off. */
    static final double[] SEES_526 = {.94, .11, -.05, -.08, 1.12, -.04, .02, .06, .92}, ROWS_526 = {1.06, 1, .94};
    static double[] second526(double[] rgb) {
        double[] out = new double[3];
        for (int r = 0; r < 3; r++) for (int c = 0; c < 3; c++) out[r] += SEES_526[3 * r + c] * rgb[c];
        return out;
    }
    /** The white of the second lens where this one has this white. Its exposure is the one that gives greens the same level. */
    static float[] second526(float[] white) {
        double[] w = second526(new double[] {white[0], white[1], white[2]});
        return new float[] {(float) (w[0] / w[1]), 1, (float) (w[2] / w[1])};
    }
    /** A scene in the light of this white, taken with the second lens. Everything else is as in {@link #scene}. */
    static ByteBuffer scene526(String name, float[] neutral, int flip, int width, int height) {
        Scene s = sceneFor(name);
        Random noise = new Random(0x9C3D_0000L + name.hashCode());
        ByteBuffer raw = ByteBuffer.allocateDirect(width * height * 2).order(ByteOrder.LITTLE_ENDIAN);
        double green = second526(new double[] {neutral[0], neutral[1], neutral[2]})[1];
        for (int y = 0; y < height; y++) for (int x = 0; x < width; x++) {
            int channel = (y & 1) * 2 + (x & 1);
            double[] rgb = s.rgb((double) x / width, (double) y / height).clone();
            for (int c = 0; c < 3; c++) rgb[c] *= neutral[c];
            double v = second526(rgb)[channel == 0 ? 0 : channel == 3 ? 2 : 1] / green;
            if (v < 0) throw new AssertionError("no lens records less than nothing");
            v = v / shadingGain(2.0 * x / (width - 1) - 1, 2.0 * y / (height - 1) - 1, channel) + .004 * noise.nextGaussian();
            int q = (int) Math.round(BLACK + Math.max(0, Math.min(1, v)) * (WHITE - BLACK));
            if (y * width + x == flip) q ^= 1;
            raw.putShort((short) q);
        }
        raw.rewind();
        return raw;
    }
    private static CameraCharacteristics characteristics526(int width, int height) {
        CameraCharacteristics first = characteristics(width, height), chars = mock(CameraCharacteristics.class);
        double[][] rows = {CM1.clone(), CM2.clone()};
        for (double[] m : rows) for (int k = 0; k < 9; k++) m[k] *= ROWS_526[k / 3];
        android.hardware.camera2.params.ColorSpaceTransform one = transform(rows[0]), two = transform(rows[1]);
        when(chars.get(any())).thenAnswer(inv -> inv.getArgument(0) == CameraCharacteristics.SENSOR_COLOR_TRANSFORM1 ? one
                : inv.getArgument(0) == CameraCharacteristics.SENSOR_COLOR_TRANSFORM2 ? two : first.get((CameraCharacteristics.Key<?>) inv.getArgument(0)));
        return chars;
    }
    /** As if the owner had photographed something colourful with both lenses and kept the match (LensMatchGolden526). */
    static AutoCloseable match526(CameraCharacteristics first, CaptureResult one, float[] white, CameraCharacteristics second, CaptureResult two, boolean ownWhite527) throws Exception {
        return (AutoCloseable) Class.forName("com.particlesdevs.photoncamera.lens.LensMatchGolden526").getMethod("match", CameraCharacteristics.class,
                CaptureResult.class, float[].class, CameraCharacteristics.class, CaptureResult.class, float[].class, double[].class)
                .invoke(null, first, one, white, second, two, says527(ownWhite527, second526(white)), SEES_526);
    }
    static boolean unmatched526;
    /** This test has no lens registry: neither of the two lenses is in it. */
    private static AutoCloseable twoLenses526(Case c, CameraCharacteristics second, CaptureResult two) throws Exception {
        AutoCloseable unknown = unknownLens525();
        Class<?> reading = Class.forName("com.particlesdevs.photoncamera.m10r.M10RLensReading518");
        Method registered = reading.getMethod("registered", String.class, String.class);
        org.mockito.MockedStatic<?> none = org.mockito.Mockito.mockStatic(reading, org.mockito.Mockito.CALLS_REAL_METHODS);
        none.when(() -> registered.invoke(null, (Object) any(), any())).thenReturn(null);
        AutoCloseable match = unmatched526 ? () -> { } : match526(characteristics(c.width, c.height), captureResult(200, NEUTRAL), NEUTRAL, second, two, c.ownWhite527);
        return () -> { match.close(); none.close(); unknown.close(); };
    }
    /** The matched lens's pictures are this lens's pictures, and without the match they are not. */
    private static void lensMatch526(Map<String, double[][]> means) throws Exception {
        for (Case c : cases()) {
            if (!c.matched526) continue;
            Case reference = new Case("reference", c.renderer, c.scene, 0, 1.0).light521(NEUTRAL).otherLens523().white(c.white).filter(c.filter);
            Bitmap own = render(reference, scene(c.scene, -1, c.width, c.height)), without;
            unmatched526 = true;
            try {
                without = render(c, scene526(c.scene, NEUTRAL, -1, c.width, c.height));
            } finally {
                unmatched526 = false;
            }
            double[][] is = patchMeans(own);
            double before = maxPatchDifference(is, patchMeans(without)), after = maxPatchDifference(is, means.get(c.name));
            System.out.println(REVISION + " " + c.name + String.format(java.util.Locale.ROOT,
                    ": largest patch difference between the two lenses %.2f code values, %.2f without the match", after, before));
            assertTrue(c.name + ": " + before + " to " + after, after <= MATCH_TOLERANCE_526 && before > 4 * after);
            greys526(c.name, is, means.get(c.name));
            own.recycle();
            without.recycle();
        }
    }
    /** Measured: 6.1 in the red of the strongest green in M10-R mode, 4.9 in M9 mode. The weakest channel of a strong colour is where a look is steepest. */
    static final double MATCH_TOLERANCE_526 = 7;
    /** Measured: 2.5. A preset's grey moves with the light as each lens reads it, which agrees to about 0.0002 Duv. */
    static final double GREY_TOLERANCE_526 = 3;
    static void greys526(String name, double[][] is, double[][] matched) {
        for (int p = 18; p < 23; p++) for (int k = 0; k < 3; k++) assertEquals(name + ": grey " + p, is[p][k], matched[p][k], GREY_TOLERANCE_526);
    }

    /** 5.25 and later: one correction of a lens's colours in all three modes, and an estimate (patches/lenscolour525). */
    private static boolean lensColour525() {
        try {
            Class.forName("com.particlesdevs.photoncamera.lens.LensColour525");
            return true;
        } catch (ClassNotFoundException before525) {
            return false;
        }
    }
    static final String LENS_SWITCH_525 = "pref_m9_phone_colour521_v523", ESTIMATE_SWITCH_525 = "pref_lens_estimate525";
    /**
     * What a phone with this camera would report as the conversion of its own JPEGs if those had LENS_521 taken out: the
     * inverse of linear sRGB to XYZ (D50), times that step, times FM.
     */
    static final int[] JPEG_525 = {184, -39, -17, -24, 181, -29, 9, -95, 214};
    static android.hardware.camera2.params.ColorSpaceTransform jpeg525() {
        Rational[] r = new Rational[9];
        for (int i = 0; i < 9; i++) r[i] = new Rational(JPEG_525[i], 128);
        return new android.hardware.camera2.params.ColorSpaceTransform(r);
    }

    /** Monochrom with the switch off, on another lens, and the estimate with its own switch off, in either mode. */
    private static void lensColour525(Map<String, String> actual, Map<String, double[][]> means) throws Exception {
        for (Case c : cases()) {
            if (c.width == W50 || c.matched526 || !(c.renderer.equals(MONO) && c.light521 != null || c.estimate525)) continue;
            off521 = true;
            try {
                Bitmap off = render(c, scene(c.scene, -1, c.width, c.height));
                if (c.light521 != LAMP_521) assertNotEquals(c.name + ": the correction did nothing", actual.get(c.name), hash(off));
                if (c.light521 == NEUTRAL) assertEquals(c.name + ": without the correction", actual.get(c.name.replace("colour525-", "").replace("estimate525", "patches")), hash(off));
                if (means.containsKey(c.name)) {
                    double[][] before = patchMeans(off), now = means.get(c.name);
                    System.out.println(REVISION + " " + c.name + String.format(java.util.Locale.ROOT,
                            ": grey patch %.1f, without the correction %.1f; orange-yellow %.1f, without %.1f; blue %.1f, without %.1f",
                            now[21][0], before[21][0], now[11][0], before[11][0], now[12][0], before[12][0]));
                    if (c.light521 == NEUTRAL) for (int k = 0; k < 3; k++) assertEquals(c.name + ": a grey moved", before[21][k], now[21][k], 0.6);
                }
                off.recycle();
            } finally {
                off521 = false;
            }
        }
        other521 = true;
        try {
            Bitmap other = render(new Case("monochrom/colour525-patches", MONO, "patches", 0, 1.0).light521(NEUTRAL), scene("patches", -1, W, H));
            assertEquals("a lens nobody measured", actual.get("monochrom/patches"), hash(other));
            other.recycle();
        } finally {
            other521 = false;
        }
        double worst = maxPatchDifference(means.get("monochrom/colour525-patches"), means.get("monochrom/colour525-patches-50mp"));
        assertTrue("50 MP chart with the lens's colours differs by " + worst, worst <= PATCH_TOLERANCE_50MP);
    }

    /** The same light and lens with the switch off, and the switch on another lens. */
    private static void phoneColour521(Map<String, String> actual, Map<String, double[][]> means) throws Exception {
        for (Case c : cases()) {
            if (c.light521 == null || c.width == W50 || c.untouched523 || c.renderer.equals(MONO) || c.estimate525 || c.matched526) continue;
            off521 = true;
            try {
                Bitmap off = render(c, scene(c.scene, -1, c.width, c.height));
                assertNotEquals(c.name + ": the switch did nothing", actual.get(c.name), hash(off));
                if (c.light521 == NEUTRAL) assertEquals("the switch is off", actual.get(c.name.replace("colour521-", "")), hash(off));
                if (means.containsKey(c.name)) {
                    double[] before = patchMeans(off)[21], now = means.get(c.name)[21];
                    System.out.println(REVISION + " " + c.name + String.format(java.util.Locale.ROOT,
                            ": grey patch %.1f %.1f %.1f, without the step %.1f %.1f %.1f", now[0], now[1], now[2], before[0], before[1], before[2]));
                    // Patches and lights are not made for each other here except in NEUTRAL, where grey must stay grey.
                    if (c.light521 == NEUTRAL) for (int k = 0; k < 3; k++) assertEquals(c.name + ": a grey moved", before[k], now[k], 0.6);
                }
                off.recycle();
            } finally {
                off521 = false;
            }
        }
        other521 = true;
        try {
            Bitmap other = render(new Case("m9/colour521-patches", COLOUR, "patches", 0, 1.0).light521(NEUTRAL), scene("patches", -1, W, H));
            assertEquals("a lens nobody measured", actual.get("m9/patches"), hash(other));
            other.recycle();
        } finally {
            other521 = false;
        }
        double worst = maxPatchDifference(means.get("m9/colour521-patches"), means.get("m9/colour521-patches-50mp"));
        assertTrue("50 MP chart with the lens's colours differs by " + worst, worst <= PATCH_TOLERANCE_50MP);
    }
    private static boolean off521, other521;

    private Object previousApp, previousKeys;

    /** The renderers read assets (the M9 firmware curves) through PhotonCamera's resources. */
    @Before
    public void installApplication() throws Exception {
        Field f = PhotonCamera.class.getDeclaredField("sPhotonCamera");
        f.setAccessible(true);
        previousApp = f.get(null);
        PhotonCamera app = mock(PhotonCamera.class);
        android.content.res.Resources resources = RuntimeEnvironment.getApplication().getResources();
        when(app.getResources()).thenReturn(resources);
        when(app.getAssets()).thenReturn(resources.getAssets());
        f.set(null, app);
        // Settings at their first-run state: every look setting takes the code's default.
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
    public void bothCamerasRenderTheGoldenScenesBitForBit() throws Exception {
        String natives = System.getenv("M9_GOLDEN_NATIVES");
        assumeTrue("M9_GOLDEN_NATIVES not set; golden render skipped", natives != null
                && new File(natives, "libm9color.so").isFile()
                && new File(natives, "libmonocolor.so").isFile()
                && new File(natives, "libm9sharpness.so").isFile()
                && new File(natives, "libopencv_java4.so").isFile());
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        System.out.println(REVISION + " java " + System.getProperty("java.version") + " " + System.getProperty("java.vendor")
                + ", OpenCV " + org.opencv.core.Core.VERSION + ", " + Runtime.getRuntime().availableProcessors() + " CPUs");

        ahead500();
        Map<String, String> actual = new TreeMap<>();
        Map<String, String> sizes = new TreeMap<>();
        Map<String, double[][]> patchMeans = new TreeMap<>();
        Map<String, Integer> sun = new TreeMap<>();
        for (Case c : cases()) {
            ByteBuffer raw = c.matched526 ? scene526(c.scene, NEUTRAL, -1, c.width, c.height) : scene(c.scene, -1, c.width, c.height);
            long started = System.nanoTime();
            Bitmap bitmap = render(c, raw);
            long renderMs = (System.nanoTime() - started) / 1_000_000L;
            actual.put(c.name, hash(bitmap));
            preview(c.name, bitmap);
            assertPlausible(c.name, bitmap);
            sizes.put(c.name, bitmap.getWidth() + "x" + bitmap.getHeight());
            if (c.scene.equals("patches") && c.rotation == 0 && c.zoom == 1.0) patchMeans.put(c.name, patchMeans(bitmap));
            if (c.scene.equals("highcontrast") && (c.white != null || c.light521 != null)) {
                int clipped = bitmap.getPixel((int) (0.72 * bitmap.getWidth()), (int) (0.18 * bitmap.getHeight()));
                assertEquals("a clipped sun, " + c.name, 0xffffff, clipped & 0xffffff);
            }
            if (c.scene.equals("highcontrast") && c.renderer.equals(MONO))
                sun.put(c.name, bitmap.getPixel((int) (0.72 * bitmap.getWidth()), (int) (0.18 * bitmap.getHeight())) & 255);
            if (c.renderer.equals(MONO)) {
                greyJpeg498(c, bitmap);
                if (c.scene.equals("lowlight") || c.name.equals("monochrom/patches-50mp")) softGrain516(c, bitmap, actual, sizes);
            }
            else if (c.scene.equals("lowlight") && c.range551 == null || c.name.equals("m9/patches-50mp")) speckle515(c, bitmap, actual, sizes);
            bitmap.recycle();
            System.out.println(REVISION + " " + c.name + " " + sizes.get(c.name) + " " + actual.get(c.name)
                    + " (" + c.width + "x" + c.height + " RAW, " + renderMs + " ms)");
        }

        if (colourFilters511()) colourFilters511(patchMeans, sun);
        if (presets518()) presets518(patchMeans);
        if (phoneColour521()) phoneColour521(actual, patchMeans);
        if (defaults523()) defaults523(actual);
        if (lensColour525()) lensColour525(actual, patchMeans);
        if (lensMatch526()) lensMatch526(patchMeans);
        if (evenColour538()) evenColour538(patchMeans);
        if (evenCorners545()) evenCorners545(patchMeans);
        if (plus551()) plus551(actual, patchMeans);
        softGrainOnEveryTone516();

        // The 50 MP readout renders the chart with the same colour and tone as 12.5 MP.
        for (String camera : new String[] {"m9", "monochrom"}) {
            double worst = maxPatchDifference(patchMeans.get(camera + "/patches"), patchMeans.get(camera + "/patches-50mp"));
            System.out.println(REVISION + " " + camera + " 50 MP vs 12.5 MP largest patch difference "
                    + String.format(java.util.Locale.ROOT, "%.3f", worst) + " code values");
            assertTrue(camera + ": 50 MP chart differs from 12.5 MP by " + worst + " code values",
                    worst <= PATCH_TOLERANCE_50MP);
        }

        // FULLRES387: a camera may describe its sensor at the binned size while delivering the full
        // readout (the 15 Ultra with the 50 MP module reports 4096 x 3072 and sends 8192 x 6144).
        // The renderers must take that RAW and draw exactly the same picture.
        for (Case c : cases()) {
            if (c.width != W50 || c.height != H50) continue;
            Bitmap binned = render(c, scene(c.scene, -1, c.width, c.height), characteristics(W, H));
            assertEquals("50 MP RAW from a sensor described at " + W + "x" + H + " renders differently: " + c.name,
                    actual.get(c.name), hash(binned));
            System.out.println(REVISION + " " + c.name + " also renders identically when the sensor is described at "
                    + W + "x" + H);
            binned.recycle();
        }

        // DARKSAVE388: a dark room, as the remosaiced 50 MP readout delivers it, puts more than half
        // of the RAW on the black level. Both cameras must still finish the picture: on 3.87 the M9
        // core failed while writing its tone notes, so the phone saved no JPEG.
        for (String renderer : new String[] {COLOUR, MONO}) {
            Case c = new Case("dark-room", renderer, "dark-room", 0, 1.0);
            Bitmap dark = render(c, darkRoom(W, H));
            String camera = renderer.equals(COLOUR) ? "m9" : "monochrom";
            assertEquals("dark room: " + camera, W + "x" + H, dark.getWidth() + "x" + dark.getHeight());
            System.out.println(REVISION + " " + camera + " renders a dark room whose RAW median sits on the black level");
            dark.recycle();
        }

        // ISOPUSH390: the 50 MP stream delivers about ISO 800 whatever it is asked for, so an
        // ISO 2500 photograph came out 1.6 stops dark. A frame that received a third of the
        // sensitivity it asked for must render as the frame that received it all.
        for (String renderer : new String[] {COLOUR, MONO}) {
            String camera = renderer.equals(COLOUR) ? "m9" : "monochrom";
            Case c = new Case("iso-push", renderer, "patches", 0, 1.0);
            Bitmap asked = render(c, scene("patches", -1, W, H), characteristics(W, H), captureResult(PUSH_ISO * 3));
            double[][] askedMeans = patchMeans(asked);
            asked.recycle();
            ByteBuffer third = thirdOfTheSignal(scene("patches", -1, W, H));
            Bitmap dark = render(c, third, characteristics(W, H), captureResult(PUSH_ISO));
            double[][] darkMeans = patchMeans(dark);
            dark.recycle();
            third.rewind();
            Bitmap pushed = renderPushed(c, third, com.particlesdevs.photoncamera.processing.RawSensitivityPush
                    .of(0, 0, PUSH_ISO * 3, PUSH_ISO));
            double[][] pushedMeans = patchMeans(pushed);
            pushed.recycle();
            double worst = maxPatchDifference(askedMeans, pushedMeans);
            double unpushed = maxPatchDifference(askedMeans, darkMeans);
            System.out.println(REVISION + " " + camera + " ISO shortfall pushed: largest patch difference "
                    + String.format(java.util.Locale.ROOT, "%.3f", worst) + " code values (unpushed "
                    + String.format(java.util.Locale.ROOT, "%.1f", unpushed) + ")");
            assertTrue(camera + ": pushed chart differs from the chart delivered as requested by " + worst,
                    worst <= PATCH_TOLERANCE_PUSH);
            assertTrue(camera + ": the shortfall should darken the chart unless pushed, " + unpushed,
                    unpushed > 10 * PATCH_TOLERANCE_PUSH);
        }

        // The exposure-plan path is exercised. Up to 4.11 its render-intent scale moved TC20 and
        // so changed the picture. From 4.12 (TONEPLACEMENT412) the photo is rendered as exposed,
        // so a plan that differs only in its intent must leave every pixel as it was.
        if (tonePlacement412()) {
            assertEquals("the plan's intent changed a photo rendered as exposed",
                    actual.get("m9/midtones"), actual.get("m9/midtones-plan"));
        } else {
            assertNotEquals("exposure plan had no effect", actual.get("m9/midtones"), actual.get("m9/midtones-plan"));
        }

        // The same input renders identically twice, for each camera.
        for (Case c : new Case[] {cases().get(0), cases().get(1)}) {
            Bitmap again = render(c, scene(c.scene, -1, c.width, c.height));
            assertEquals("repeat render differs: " + c.name, actual.get(c.name), hash(again));
            again.recycle();
        }
        // A single flipped bit in the RAW changes the output: the check is sensitive.
        for (Case c : new Case[] {cases().get(0), cases().get(1)}) {
            Bitmap flipped = render(c, scene(c.scene, (c.height / 2) * c.width + c.width / 2, c.width, c.height));
            assertNotEquals("one-bit RAW change not detected: " + c.name, actual.get(c.name), hash(flipped));
            flipped.recycle();
        }

        M9GoldenLookCases.addHashes(actual, sizes);

        JSONObject record = new JSONObject().put("revision", REVISION).put("width", W).put("height", H)
                .put("java", System.getProperty("java.version")).put("opencv", org.opencv.core.Core.VERSION);
        JSONObject hashes = new JSONObject();
        for (Map.Entry<String, String> e : actual.entrySet()) hashes.put(e.getKey(), e.getValue());
        record.put("sha256", hashes);
        JSONObject dims = new JSONObject();
        for (Map.Entry<String, String> e : sizes.entrySet()) dims.put(e.getKey(), e.getValue());
        record.put("outputSize", dims);
        String recordPath = System.getenv("M9_GOLDEN_RECORD");
        if (recordPath != null) Files.write(new File(recordPath).toPath(), (record.toString(2) + "\n").getBytes(StandardCharsets.UTF_8));

        String expectedPath = System.getenv("M9_GOLDEN_EXPECTED");
        if (expectedPath != null) {
            JSONObject pinned = new JSONObject(new String(Files.readAllBytes(new File(expectedPath).toPath()), StandardCharsets.UTF_8))
                    .getJSONObject("sha256");
            List<String> problems = new ArrayList<>();
            TreeSet<String> names = new TreeSet<>(actual.keySet());
            java.util.Iterator<String> it = pinned.keys();
            while (it.hasNext()) names.add(it.next());
            for (String name : names) {
                String want = pinned.optString(name, null), got = actual.get(name);
                if (want == null) problems.add(name + ": not pinned (got " + got + ")");
                else if (got == null) problems.add(name + ": pinned but not rendered");
                else if (!want.equals(got)) problems.add(name + ": expected " + want + ", got " + got);
            }
            assertTrue("Golden render changed:\n" + String.join("\n", problems), problems.isEmpty());
        }
    }

    /**
     * COLOURSPECKLE515: the step an M9 photo takes after its colour, from the library M9 mode has loaded. The pins without
     * "+speckle515" are the picture before it, so they show that the M9 look itself has not moved.
     */
    private static void speckle515(Case c, Bitmap bitmap, Map<String, String> actual, Map<String, String> sizes) throws Exception {
        double[][] before = c.scene.equals("patches") ? patchMeans(bitmap) : null;
        double[][] cutOff = before == null ? null : patchCutOff(bitmap);
        JSONObject record = com.particlesdevs.photoncamera.processing.ColourSpeckle515.apply(bitmap, null);
        System.out.println(REVISION + " " + c.name + " speckle515 " + record);
        assertEquals(c.name + ": speckle step", "CLEANED", record.getString("status"));
        String name = c.name + "+speckle515";
        actual.put(name, hash(bitmap));
        sizes.put(name, bitmap.getWidth() + "x" + bitmap.getHeight());
        preview(name, bitmap);
        assertTrue(name + " is the picture before it", !actual.get(name).equals(actual.get(c.name)));
        if (before == null) return;
        // Where a channel is cut off at black or white, its noise reaches one way only, so evening it out moves the mean a little.
        double[][] after = patchMeans(bitmap);
        double worst = 0, worstCutOff = 0;
        for (int p = 0; p < 24; p++) for (int k = 0; k < 3; k++) {
            double moved = Math.abs(after[p][k] - before[p][k]);
            if (cutOff[p][k] < 0.01) worst = Math.max(worst, moved); else worstCutOff = Math.max(worstCutOff, moved);
        }
        System.out.println(REVISION + " " + name + String.format(java.util.Locale.ROOT,
                " largest patch change %.3f code values, %.3f where a channel is cut off", worst, worstCutOff));
        assertTrue(name + ": a chart colour moved by " + worst, worst <= 0.5);
        assertTrue(name + ": a cut-off chart colour moved by " + worstCutOff, worstCutOff <= 1.5);
    }

    /** The share of each channel of each patch that is at 0 or 255, over the same pixels as {@link #patchMeans}. */
    private static double[][] patchCutOff(Bitmap b) {
        int w = b.getWidth(), h = b.getHeight();
        double[][] share = new double[24][3];
        int[] row = new int[w];
        for (int p = 0; p < 24; p++) {
            int col = p % 6, rowIndex = p / 6;
            int x0 = (int) Math.ceil((col + 0.25) * w / 6.0), x1 = (int) Math.floor((col + 0.75) * w / 6.0);
            int y0 = (int) Math.ceil((rowIndex + 0.25) * h / 4.0), y1 = (int) Math.floor((rowIndex + 0.75) * h / 4.0);
            for (int y = y0; y < y1; y++) {
                b.getPixels(row, 0, w, 0, y, w, 1);
                for (int x = x0; x < x1; x++) for (int k = 0; k < 3; k++) {
                    int v = row[x] >> (16 - 8 * k) & 255;
                    if (v == 0 || v == 255) share[p][k]++;
                }
            }
            for (int k = 0; k < 3; k++) share[p][k] /= (double) (x1 - x0) * (y1 - y0);
        }
        return share;
    }

    private static com.particlesdevs.photoncamera.renderprofile.ProfileCapture.Snapshot monochrom516(Map<String, Object> settings) {
        return new com.particlesdevs.photoncamera.renderprofile.ProfileCapture.Snapshot(
                com.particlesdevs.photoncamera.renderprofile.RenderProfile.MONOCHROM, settings);
    }

    /** MONOGRAIN516: the step a finished Monochrom photo takes when "Softer grain" is on, and only then. */
    private static JSONObject softGrain516(Bitmap bitmap, boolean on) throws Exception {
        android.hardware.camera2.CaptureRequest photo = mock(android.hardware.camera2.CaptureRequest.class);
        when(photo.getTag()).thenReturn(monochrom516(on ? Collections.singletonMap("pref_mono_soft_grain516", "1") : Collections.emptyMap()));
        return com.particlesdevs.photoncamera.monochrom.render.MonoGrain516.apply(bitmap, photo);
    }

    /**
     * MONOGRAIN516: the pins without "+softgrain516" are the picture before the step, which is also the picture of everyone who
     * leaves the switch off.
     */
    private static void softGrain516(Case c, Bitmap bitmap, Map<String, String> actual, Map<String, String> sizes) throws Exception {
        assertEquals("OFF", softGrain516(bitmap, false).getString("status"));
        assertEquals(c.name + ": changed with the switch off", actual.get(c.name), hash(bitmap));
        double[][] before = c.scene.equals("patches") ? patchMeans(bitmap) : null;
        double[][] cutOff = before == null ? null : patchCutOff(bitmap);
        JSONObject record = softGrain516(bitmap, true);
        System.out.println(REVISION + " " + c.name + " softgrain516 " + record);
        assertEquals(c.name + ": softer grain", "SOFTENED", record.getString("status"));
        String name = c.name + "+softgrain516";
        actual.put(name, hash(bitmap));
        sizes.put(name, bitmap.getWidth() + "x" + bitmap.getHeight());
        preview(name, bitmap);
        assertTrue(name + " is the picture before it", !actual.get(name).equals(actual.get(c.name)));
        if (before == null) return;
        double[][] after = patchMeans(bitmap);
        double worst = 0, worstCutOff = 0;
        for (int p = 0; p < 24; p++) for (int k = 0; k < 3; k++) {
            double moved = Math.abs(after[p][k] - before[p][k]);
            if (cutOff[p][k] < 0.01) worst = Math.max(worst, moved); else worstCutOff = Math.max(worstCutOff, moved);
        }
        System.out.println(REVISION + " " + name + String.format(java.util.Locale.ROOT,
                " largest patch change %.3f code values, %.3f where it is cut off", worst, worstCutOff));
        assertTrue(name + ": a chart grey moved by " + worst, worst <= 0.1);
        assertTrue(name + ": a cut-off chart grey moved by " + worstCutOff, worstCutOff <= 0.5);
    }

    /** MONOGRAIN516: a toned photo, as the renderer really tones it, gets the softer grain of the untoned one in its own tone. */
    private static void softGrainOnEveryTone516() throws Exception {
        ByteBuffer raw = scene("lowlight", -1, W, H);
        Bitmap plain = render(new Case("monochrom/lowlight", MONO, "lowlight", 0, 1.0), raw);
        int[] was = pixels516(plain);
        assertEquals("SOFTENED", softGrain516(plain, true).getString("status"));
        int[] is = pixels516(plain);
        plain.recycle();
        for (int hue = 0; hue < 3; hue++) for (int strength = 1; strength <= 2; strength++) {
            Map<String, Object> tone = new TreeMap<>();
            tone.put("pref_mono_toning_hue_key", String.valueOf(hue));
            tone.put("pref_mono_toning_strength_key", String.valueOf(strength));
            String name = "monochrom/lowlight tone " + hue + "/" + strength;
            Bitmap toned = render(new Case(name, MONO, "lowlight", 0, 1.0).settings(tone), scene("lowlight", -1, W, H));
            int[] before = pixels516(toned);
            assertEquals(name, "SOFTENED", softGrain516(toned, true).getString("status"));
            int[] after = pixels516(toned);
            toned.recycle();
            // The colour this tone gives each brightness, read from the two pictures before the step.
            int[] colour = new int[256];
            for (int i = 0; i < was.length; i++) colour[was[i] & 255] = before[i];
            int coloured = 0;
            for (int i = 0; i < was.length; i++) {
                int expected = colour[is[i] & 255];
                if (expected == 0) continue; // a brightness only the softer picture has
                if (expected != after[i]) throw new AssertionError(name + ": pixel " + i + " is " + Integer.toHexString(after[i])
                        + ", not " + Integer.toHexString(expected));
                if ((expected >> 16 & 255) != (expected & 255)) coloured++;
            }
            assertTrue(name + ": not toned", coloured > was.length / 2);
        }
        System.out.println(REVISION + " softgrain516 is the same on all six tones");
    }

    private static int[] pixels516(Bitmap b) {
        int[] all = new int[b.getWidth() * b.getHeight()];
        b.getPixels(all, 0, b.getWidth(), 0, 0, b.getWidth(), b.getHeight());
        return all;
    }

    /**
     * DARKSAVE388: six in ten samples exactly on the black level, the rest one to three codes
     * above it, and a dimly lit window in the middle.
     */
    static ByteBuffer darkRoom(int w, int h) {
        Random r = new Random(388);
        ByteBuffer raw = ByteBuffer.allocateDirect(w * h * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                boolean lit = Math.abs(x - w / 2) < w / 10 && Math.abs(y - h / 2) < h / 4;
                int q = lit ? BLACK + 40 + r.nextInt(80)
                        : r.nextInt(10) < 6 ? BLACK : BLACK + 1 + r.nextInt(3);
                raw.putShort((short) q);
            }
        }
        raw.rewind();
        return raw;
    }

    // ---------------------------------------------------------------- rendering

    static Bitmap render(Case c, ByteBuffer raw) throws Exception {
        return render(c, raw, characteristics(c.width, c.height));
    }

    static Bitmap render(Case c, ByteBuffer raw, CameraCharacteristics chars) throws Exception {
        return render(c, raw, chars, captureResult());
    }

    /**
     * Renders with an ISOPUSH390 push in force, as the renderer's save path sets it for a still
     * whose camera delivered less sensitivity than the request asked for.
     */
    static Bitmap renderPushed(Case c, ByteBuffer raw,
                               com.particlesdevs.photoncamera.processing.RawSensitivityPush push) throws Exception {
        Field f = Class.forName(c.renderer).getDeclaredField("SENSITIVITY_PUSH_390");
        f.setAccessible(true);
        @SuppressWarnings("unchecked")
        ThreadLocal<Object> slot = (ThreadLocal<Object>) f.get(null);
        slot.set(push);
        try {
            return render(c, raw, characteristics(c.width, c.height), captureResult(push.deliveredIso));
        } finally {
            slot.remove();
        }
    }

    /** The scene as a sensor at a third of the sensitivity records it (signal above black / 3). */
    static ByteBuffer thirdOfTheSignal(ByteBuffer raw) {
        ByteBuffer out = ByteBuffer.allocateDirect(raw.capacity()).order(ByteOrder.LITTLE_ENDIAN);
        raw.rewind();
        while (raw.remaining() >= 2) {
            int q = raw.getShort() & 0xffff;
            out.putShort((short) (BLACK + Math.round((q - BLACK) / 3.0)));
        }
        out.rewind();
        return out;
    }

    static Bitmap render(Case c, ByteBuffer raw, CameraCharacteristics chars, CaptureResult result) throws Exception {
        Class<?> renderer = Class.forName(c.renderer);
        float[] black = {BLACK, BLACK, BLACK, BLACK};
        Object core;
        if (c.renderer.equals(COLOUR)) {
            Method m = method(renderer, "renderNativeSourceProduction1P", 13);
            float[] neutral = c.light521 == null ? NEUTRAL.clone() : c.light521.clone();
            if (c.light521 != null && c.light521 != NEUTRAL) result = captureResult(200, c.light521);
            if (c.estimate525) result = withJpegColours525(result);
            if (c.matched526) {
                neutral = says527(c.ownWhite527, second526(NEUTRAL));
                chars = characteristics526(c.width, c.height);
                result = captureResult(200, neutral);
            }
            if (c.tinted538) result = withShade538(result);
            if (c.dim545) result = withShade(result, shade545());
            try (AutoCloseable shade = c.tinted538 ? usual538() : c.dim545 ? known545() : null;
                    AutoCloseable corners = c.dim545 ? new com.particlesdevs.photoncamera.renderprofile.ProfileCapture.Snapshot(
                            com.particlesdevs.photoncamera.renderprofile.RenderProfile.M9, Collections.singletonMap(CORNERS_545, switch545())).open() : null;
                    AutoCloseable lens = c.matched526 ? twoLenses526(c, chars, result) : c.estimate525 ? unknownLens525() : c.light521 == null || other521 || c.otherLens523 ? null : lens521();
                    AutoCloseable range = c.range551 == null ? null : range551(c.range551);
                    org.mockito.MockedStatic<?> chosen = c.shift551 != null ? shift551(c.shift551) : c.white == null && c.light521 == null ? null : white518(c, chars, result)) {
                if (c.ownWhite527) neutral = auto527(chars, result);
                core = m.invoke(null, raw, c.width, c.height, black, WHITE, neutral, c.rotation, 0.0,
                        chars, result, RGGB, c.plan ? exposurePlan() : null, c.zoom);
            }
            if (c.light521 != null) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                JSONObject record = ((JSONObject) notes.get(core)).getJSONObject("m9PhoneColour521");
                assertEquals(c.name, !off521, record.getBoolean("on"));
                assertEquals(c.name, !off521 && !other521 && !c.otherLens523, record.getBoolean("measuredLens"));
                if (c.estimate525) assertEquals(c.name, off521 ? "OFF" : "USED", off521 ? "OFF" : record.getJSONObject("estimate525").getString("status"));
                if (c.matched526 && !unmatched526) assertEquals(c.name, "MATCHED", record.getJSONObject("estimate525").getString("status"));
                if (!off521 && !other521 && !c.otherLens523) {
                    assertEquals(c.name, c.light521 == DAY_521 ? 1 : c.light521 == LAMP_521 ? 0 : 0.6, record.getDouble("colourShare"), 0.1);
                    // M9TRUELIGHT522: the light that is there, in daylight too; 5.21 had it only where a lamp took part.
                    if (record.has("trueLight")) assertTrue(c.name, record.getBoolean("trueLight"));
                    else assertEquals(c.name, c.light521 != DAY_521, record.getBoolean("lampReading"));
                }
            }
            // M9STEPS492: the code they stand in for gives the same photo, so a native step that
            // always declines would go unnoticed.
            if (nativeSteps492()) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                JSONObject steps = ((JSONObject) notes.get(core)).getJSONObject("nativeSteps492");
                for (String step : new String[] {"lensShading", "scaleRestore", "meterShrink"}) {
                    // M9PLUS551: the range step brings the brightness back as well, so nothing is left for this one.
                    boolean ranged = c.range551 != null && !c.range551.equals("OFF");
                    assertEquals(c.name + " " + step, ranged && step.equals("scaleRestore") ? "not_needed" : "native", steps.getString(step));
                    if (ranged) assertEquals(c.name, "applied", ((JSONObject) notes.get(core)).getJSONObject("range551").getString("state"));
                }
            }
            // M9PROCESSORUSE500: every step of the photo is in the record.
            if (ahead500 != null) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                org.json.JSONArray use = ((JSONObject) notes.get(core)).getJSONObject("processorUse500").getJSONArray("steps");
                StringBuilder names = new StringBuilder();
                for (int i = 0; i < use.length(); i++) names.append(use.getJSONObject(i).getString("step")).append(' ');
                assertEquals(c.name, "raw_scale_and_shading noise_filter_and_demosaic noise_step scale_back_and_meter colour ",
                        names.toString());
            }
            // M9ONEPASS497: likewise the three steps that its single pass replaces.
            if (onePass497()) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                assertEquals(c.name + ": not coloured in one pass", "used", ((JSONObject) notes.get(core))
                        .getJSONObject("colourTrial1C").getJSONObject("onePass497").getString("status"));
            }
        } else {
            Method m = method(renderer, "renderNativeSourceProduction1P", 12);
            Map<String, Object> taken = new TreeMap<>(c.settings);
            if (c.filter != null) taken.put("pref_mono_colour_filter", c.filter);
            // LENSCOLOUR525: untouched, the correction is on and the estimate off, as on a new installation.
            if (off521) taken.put(LENS_SWITCH_525, "0");
            if (c.estimate525) taken.put(ESTIMATE_SWITCH_525, "1");
            float[] neutral = c.light521 == null ? NEUTRAL.clone() : c.light521.clone();
            if (c.light521 != null && c.light521 != NEUTRAL) result = captureResult(200, c.light521);
            if (c.estimate525) result = withJpegColours525(result);
            if (c.matched526) {
                neutral = says527(c.ownWhite527, second526(NEUTRAL));
                chars = characteristics526(c.width, c.height);
                result = captureResult(200, neutral);
            }
            if (c.tinted538) result = withShade538(result);
            if (c.dim545) {
                result = withShade(result, shade545());
                taken.put(CORNERS_545, switch545());
            }
            try (AutoCloseable shade = c.tinted538 ? usual538() : c.dim545 ? known545() : null;
                    AutoCloseable settings = taken.isEmpty() ? () -> { } : monochrom516(taken).open();
                    AutoCloseable lens = c.matched526 ? twoLenses526(c, chars, result) : c.estimate525 ? unknownLens525() : c.light521 == null || other521 || c.otherLens523 ? null : lens521()) {
                if (c.ownWhite527) neutral = auto527(chars, result);
                core = m.invoke(null, raw, c.width, c.height, black, WHITE, neutral, c.rotation, 0.0,
                        chars, result, RGGB, c.zoom);
            }
            if (c.light521 != null) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                String record = notes.get(core).toString();
                assertTrue(c.name + ": the correction is not in the photo's record", record.contains("\"lensColour525\":{"));
                JSONObject step = new JSONObject(record.substring(record.indexOf("\"lensColour525\":{") + 16));
                assertEquals(c.name, !off521, step.getBoolean("on"));
                assertEquals(c.name, !off521 && !other521 && !c.otherLens523, step.getBoolean("measuredLens"));
                if (c.estimate525 && !off521) assertEquals(c.name, "USED", step.getJSONObject("estimate525").getString("status"));
                if (c.matched526 && !unmatched526) assertEquals(c.name, "MATCHED", step.getJSONObject("estimate525").getString("status"));
            }
            if (c.filter != null) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                assertTrue(c.name + ": the photo's record does not name its filter",
                        notes.get(core).toString().contains("\"filter\":\"" + c.filter + "\""));
            }
            // MONORUNS491: the separate steps can render the photo too, so a one-pass render that
            // always declines would go unnoticed.
            if (onePass491()) {
                Field notes = core.getClass().getDeclaredField("diagnostics");
                notes.setAccessible(true);
                assertTrue(c.name + ": not rendered in one pass",
                        ((JSONObject) notes.get(core)).getBoolean("onePassRender491"));
            }
        }
        if (c.tinted538) {
            Field notes = core.getClass().getDeclaredField("diagnostics");
            notes.setAccessible(true);
            told538(c.name, (JSONObject) notes.get(core));
        }
        if (c.dim545) {
            Field notes = core.getClass().getDeclaredField("diagnostics");
            notes.setAccessible(true);
            told545(c.name, (JSONObject) notes.get(core));
        }
        Field f = core.getClass().getDeclaredField("bitmap");
        f.setAccessible(true);
        return (Bitmap) f.get(core);
    }

    static final String[] WHITES_518 = {"TUNGSTEN", "SUNLIGHT", "SHADE"};

    /** 5.18 and later: a chosen M9 white is used in the light the photo reports (patches/m9white518). */
    private static boolean presets518() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.M9PresetLight518");
            return true;
        } catch (ClassNotFoundException before518) {
            return false;
        }
    }

    /** The photo's settings as M9CaptureParameters.withSceneWhite resolves them for a chosen white. */
    private static org.mockito.MockedStatic<?> white518(Case c, CameraCharacteristics chars, CaptureResult result) throws Exception {
        com.particlesdevs.photoncamera.m9.M9WhiteBalance dial =
                com.particlesdevs.photoncamera.m9.M9WhiteBalance.decode(c.white == null ? "AUTO" : c.white);
        Class<?> light = Class.forName("com.particlesdevs.photoncamera.m9.M9PresetLight518"), white = com.particlesdevs.photoncamera.m9.M9WhiteBalance.class;
        // LENSEVEN527 has to know the lens.
        Object lit = lensEven527() ? light.getMethod("forPhoto", white, CameraCharacteristics.class, CaptureResult.class).invoke(null, dial, chars, result)
                : light.getMethod("forPhoto", white, CaptureResult.class).invoke(null, dial, result);
        if (c.white != null) assertNotEquals("the light was not taken from the photo's record", dial, lit);
        org.mockito.MockedStatic<com.particlesdevs.photoncamera.processing.render.M9CaptureParameters> capture =
                org.mockito.Mockito.mockStatic(com.particlesdevs.photoncamera.processing.render.M9CaptureParameters.class,
                        org.mockito.Mockito.CALLS_REAL_METHODS);
        capture.when(com.particlesdevs.photoncamera.processing.render.M9CaptureParameters::whiteBalance)
                .thenReturn((com.particlesdevs.photoncamera.m9.M9WhiteBalance) lit);
        if (c.light521 != null && !c.untouched523) {
            if (lensColour525()) {
                Object choice = Class.forName("com.particlesdevs.photoncamera.lens.LensColour525$Choice").getConstructor(boolean.class, boolean.class).newInstance(!off521, c.estimate525);
                Method both = com.particlesdevs.photoncamera.processing.render.M9CaptureParameters.class.getMethod("lens525");
                capture.when(() -> both.invoke(null)).thenReturn(choice);
            } else {
                Method on = com.particlesdevs.photoncamera.processing.render.M9CaptureParameters.class.getMethod("phoneColour521");
                capture.when(() -> on.invoke(null)).thenReturn(!off521);
            }
        }
        return capture;
    }

    /** From Tungsten to Shade a grey goes from blue to orange, and its brightness stays. */
    private static void presets518(Map<String, double[][]> means) {
        double before = -1000;
        for (String white : WHITES_518) {
            double[] grey = means.get("m9/white-" + white.toLowerCase(java.util.Locale.ROOT))[21], auto = means.get("m9/patches")[21];
            System.out.println(REVISION + " m9 " + white + String.format(java.util.Locale.ROOT,
                    ": grey patch %.1f %.1f %.1f, on Auto %.1f %.1f %.1f", grey[0], grey[1], grey[2], auto[0], auto[1], auto[2]));
            assertTrue(white + " is not warmer than the white before it", grey[0] - grey[2] > before + 10);
            assertTrue(white + " moved a grey's brightness", Math.abs(grey[1] - auto[1]) < 12);
            before = grey[0] - grey[2];
        }
    }

    static final String[] FILTERS_511 = {"YELLOW", "ORANGE", "RED"};

    /** 5.11 and later: colour filters for Monochrom photos (patches/monofilter511). */
    private static boolean colourFilters511() {
        try {
            Class.forName("com.particlesdevs.photoncamera.monochrom.render.MonoFilter511");
            return true;
        } catch (ClassNotFoundException before511) {
            return false;
        }
    }

    /** Every filter darkens blue, and red patches go lighter from yellow to red. Greys keep their value and a clipped sun stays white. */
    private static void colourFilters511(Map<String, double[][]> means, Map<String, Integer> sun) {
        double[][] before = means.get("monochrom/patches"), plain = before;
        for (String filter : FILTERS_511) {
            double[][] now = means.get("monochrom/filter-" + filter.toLowerCase(java.util.Locale.ROOT));
            double grey = 0;
            for (int p = 19; p < 24; p++) grey = Math.max(grey, Math.abs(now[p][0] - plain[p][0]));
            System.out.println(REVISION + " monochrom " + filter + String.format(java.util.Locale.ROOT,
                    ": blue patch %.1f to %.1f, red patch %.1f to %.1f, greys within %.2f", plain[12][0], now[12][0],
                    plain[14][0], now[14][0], grey));
            assertTrue(filter + " moved a grey by " + grey, grey <= 1.0);
            assertTrue(filter + " did not darken blue", now[12][0] < plain[12][0] - 40);
            assertTrue(filter + " did not lighten red", now[14][0] > before[14][0] + 2);
            before = now;
        }
        System.out.println(REVISION + " monochrom clipped sun " + sun.get("monochrom/highcontrast") + ", through RED "
                + sun.get("monochrom/filter-red-sun"));
        assertEquals("a clipped sun through red", sun.get("monochrom/highcontrast"), sun.get("monochrom/filter-red-sun"), 1);
    }

    private static String ahead500;

    /** 5.00 and later: the meter's comparison with OpenCV runs before the photo needs it, on a thread of its own. */
    private static void ahead500() throws Exception {
        Method start;
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.render.M9ProcessorUse500");
            start = method(Class.forName("com.particlesdevs.photoncamera.m9.render.M9Steps492"), "checkAhead", 0);
        } catch (ClassNotFoundException before500) {
            return;
        }
        long started = System.nanoTime();
        start.invoke(null);
        long returned = System.nanoTime();
        Field answer = Class.forName("com.particlesdevs.photoncamera.m9.render.M9Steps492").getDeclaredField("shrinkMatches");
        answer.setAccessible(true);
        while (answer.get(null) == null && System.nanoTime() - started < 60_000_000_000L) Thread.sleep(1);
        assertEquals("the comparison ahead of the photo gave no answer", Boolean.TRUE, answer.get(null));
        ahead500 = "started in " + (returned - started) / 1000 / 1000.0 + " ms, answered after "
                + (System.nanoTime() - started) / 1_000_000L + " ms";
        System.out.println(REVISION + " meter comparison ahead of the photo: " + ahead500);
    }

    /** 4.92 and later: lens shading, the scale restore and the meter's reduction are native (patches/m9overlap492). */
    private static boolean nativeSteps492() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.render.M9Steps492");
            return true;
        } catch (ClassNotFoundException before492) {
            return false;
        }
    }

    /**
     * 4.98 and later: the native code compresses a finished Monochrom photo to the usual JPEG's bytes, and
     * the save queue writes the right files in each save mode (patches/monojpeg498).
     */
    private static void greyJpeg498(Case c, Bitmap bitmap) throws Exception {
        Class<?> check, save;
        try {
            Class.forName("com.particlesdevs.photoncamera.processing.GreyStrips498");
        } catch (ClassNotFoundException before498) {
            return;
        }
        check = Class.forName("com.particlesdevs.photoncamera.processing.GreyPhoto498");
        System.out.println(REVISION + " " + c.name + " JPEG straight from the picture: "
                + check.getMethod("check", Bitmap.class).invoke(null, bitmap));
        if (!c.name.equals("monochrom/midtones")) return;
        save = Class.forName("com.particlesdevs.photoncamera.monochrom.render.MonoSave498");
        System.out.println(REVISION + " " + c.name + " saved:" + method(save, "check", 7).invoke(null,
                PhotonCamera.getAppContext(), bitmap, scene(c.scene, -1, c.width, c.height), c.width, c.height,
                characteristics(c.width, c.height), captureResult()));
    }

    /** 4.97 and later: one native pass sharpens, prepares and colours the M9 photo (patches/m9onepass497). */
    private static boolean onePass497() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.render.M9SharpnessStage$Plan");
            return true;
        } catch (ClassNotFoundException before497) {
            return false;
        }
    }

    /** 4.91 and later: one native pass renders the Monochrom photo (patches/monoruns491). */
    private static boolean onePass491() {
        try {
            Class.forName("com.particlesdevs.photoncamera.monochrom.render.MonoRuns491");
            return true;
        } catch (ClassNotFoundException absent) {
            return false;
        }
    }

    /** 4.12 and later: the photo no longer applies TC20 (patches/toneplacement412). */
    private static boolean tonePlacement412() {
        try {
            Class.forName("com.particlesdevs.photoncamera.m9.preview.M9TonePlacement412");
            return true;
        } catch (ClassNotFoundException absent) {
            return false;
        }
    }

    /**
     * A Photo-mode plan whose reference exposure is a third of a stop above the frame's
     * (ISO 200 at 1/100 s planned, ISO 200 at 1/125 s captured), so the render-intent scale is 0.8.
     */
    static com.particlesdevs.photoncamera.m9.M9ExposurePlan1A exposurePlan() {
        return new com.particlesdevs.photoncamera.m9.M9ExposurePlan1A(1, 0, 0, "0", "PHOTO",
                200, 8_000_000L, 200, 10_000_000L, 200, 8_000_000L, 0.0, 0.0, "golden", 0L, 0, 100);
    }

    static Method method(Class<?> owner, String name, int params) {
        for (Method m : owner.getDeclaredMethods()) {
            if (m.getName().equals(name) && m.getParameterCount() == params) {
                m.setAccessible(true);
                return m;
            }
        }
        throw new AssertionError("renderer entry point not found: " + owner.getName() + "." + name + "/" + params);
    }

    /**
     * Mean 8-bit RGB of the middle half of each of the 24 chart patches, located by the same
     * fractions of the frame as the scene, so 12.5 MP and 50 MP renders can be compared.
     */
    static double[][] patchMeans(Bitmap b) {
        int w = b.getWidth(), h = b.getHeight();
        double[][] means = new double[24][3];
        int[] row = new int[w];
        for (int p = 0; p < 24; p++) {
            int col = p % 6, rowIndex = p / 6;
            int x0 = (int) Math.ceil((col + 0.25) * w / 6.0), x1 = (int) Math.floor((col + 0.75) * w / 6.0);
            int y0 = (int) Math.ceil((rowIndex + 0.25) * h / 4.0), y1 = (int) Math.floor((rowIndex + 0.75) * h / 4.0);
            double r = 0, g = 0, bl = 0;
            long n = 0;
            for (int y = y0; y < y1; y++) {
                b.getPixels(row, 0, w, 0, y, w, 1);
                for (int x = x0; x < x1; x++) {
                    int v = row[x];
                    r += (v >> 16) & 255; g += (v >> 8) & 255; bl += v & 255; n++;
                }
            }
            means[p][0] = r / n; means[p][1] = g / n; means[p][2] = bl / n;
        }
        return means;
    }

    static double maxPatchDifference(double[][] a, double[][] b) {
        double worst = 0;
        for (int p = 0; p < a.length; p++) {
            for (int k = 0; k < 3; k++) worst = Math.max(worst, Math.abs(a[p][k] - b[p][k]));
        }
        return worst;
    }

    /** Never pin a broken render: the image must have real content, not be blank or flat. */
    static void assertPlausible(String name, Bitmap b) {
        int w = b.getWidth(), h = b.getHeight();
        int[] row = new int[w];
        long n = 0;
        double sum = 0;
        int lo = 255, hi = 0;
        for (int y = 0; y < h; y += 16) {
            b.getPixels(row, 0, w, 0, y, w, 1);
            for (int x = 0; x < w; x += 16) {
                int v = row[x];
                int luma = (299 * ((v >> 16) & 255) + 587 * ((v >> 8) & 255) + 114 * (v & 255)) / 1000;
                sum += luma; n++;
                lo = Math.min(lo, luma); hi = Math.max(hi, luma);
            }
        }
        double mean = sum / n;
        assertTrue(name + ": implausible render, mean " + mean + ", range " + lo + ".." + hi,
                mean > 4 && mean < 251 && hi - lo > 24);
    }

    /** Optional 1/8-size preview (binary PPM) of a render, when M9_GOLDEN_PREVIEW names a directory. */
    static void preview(String name, Bitmap b) throws Exception {
        String dir = System.getenv("M9_GOLDEN_PREVIEW");
        if (dir == null) return;
        int w = b.getWidth() / 8, h = b.getHeight() / 8;
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        out.write(("P6\n" + w + " " + h + "\n255\n").getBytes(StandardCharsets.US_ASCII));
        int[] row = new int[b.getWidth()];
        for (int y = 0; y < h; y++) {
            b.getPixels(row, 0, b.getWidth(), 0, y * 8, b.getWidth(), 1);
            for (int x = 0; x < w; x++) {
                int v = row[x * 8];
                out.write((v >> 16) & 255); out.write((v >> 8) & 255); out.write(v & 255);
            }
        }
        File file = new File(dir, name.replace('/', '_') + ".ppm");
        file.getParentFile().mkdirs();
        Files.write(file.toPath(), out.toByteArray());
    }

    static String hash(Bitmap b) throws Exception {
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        int w = b.getWidth(), h = b.getHeight();
        sha.update(ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(w).putInt(h).array());
        int[] row = new int[w];
        ByteBuffer bytes = ByteBuffer.allocate(w * 4).order(ByteOrder.LITTLE_ENDIAN);
        for (int y = 0; y < h; y++) {
            b.getPixels(row, 0, w, 0, y, w, 1);
            bytes.clear();
            bytes.asIntBuffer().put(row);
            sha.update(bytes.array());
        }
        StringBuilder s = new StringBuilder();
        for (byte x : sha.digest()) s.append(String.format("%02x", x));
        return s.toString();
    }

    // ---------------------------------------------------------------- camera metadata

    static ColorSpaceTransform transform(double[] m) {
        Rational[] r = new Rational[9];
        for (int i = 0; i < 9; i++) r[i] = new Rational((int) Math.round(m[i] * 1_000_000), 1_000_000);
        return new ColorSpaceTransform(r);
    }

    static CameraCharacteristics characteristics(int width, int height) {
        Map<CameraCharacteristics.Key<?>, Object> v = new LinkedHashMap<>();
        v.put(CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE, new Size(width, height));
        v.put(CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE, new Rect(0, 0, width, height));
        v.put(CameraCharacteristics.SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE, new Rect(0, 0, width, height));
        v.put(CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT, RGGB);
        v.put(CameraCharacteristics.SENSOR_INFO_WHITE_LEVEL, WHITE);
        v.put(CameraCharacteristics.SENSOR_COLOR_TRANSFORM1, transform(CM1));
        v.put(CameraCharacteristics.SENSOR_COLOR_TRANSFORM2, transform(CM2));
        v.put(CameraCharacteristics.SENSOR_FORWARD_MATRIX1, transform(FM));
        v.put(CameraCharacteristics.SENSOR_FORWARD_MATRIX2, transform(FM));
        v.put(CameraCharacteristics.SENSOR_CALIBRATION_TRANSFORM1, transform(CAL));
        v.put(CameraCharacteristics.SENSOR_CALIBRATION_TRANSFORM2, transform(CAL));
        v.put(CameraCharacteristics.SENSOR_REFERENCE_ILLUMINANT1, CameraCharacteristics.SENSOR_REFERENCE_ILLUMINANT1_STANDARD_A);
        v.put(CameraCharacteristics.SENSOR_REFERENCE_ILLUMINANT2, (byte) CameraCharacteristics.SENSOR_REFERENCE_ILLUMINANT1_D65);
        CameraCharacteristics chars = mock(CameraCharacteristics.class);
        when(chars.get(any())).thenAnswer(inv -> v.get(inv.getArgument(0)));
        return chars;
    }

    /** The same photo's record from a phone that reports the colours of its own JPEGs. */
    private static CaptureResult withJpegColours525(CaptureResult photo) {
        CaptureResult result = mock(CaptureResult.class);
        android.hardware.camera2.params.ColorSpaceTransform jpeg = jpeg525();
        when(result.get(any())).thenAnswer(inv -> inv.getArgument(0) == CaptureResult.COLOR_CORRECTION_TRANSFORM ? jpeg : photo.get((CaptureResult.Key<?>) inv.getArgument(0)));
        return result;
    }

    static CaptureResult captureResult() throws Exception {
        return captureResult(200);
    }

    static CaptureResult captureResult(int iso) throws Exception {
        return captureResult(iso, NEUTRAL);
    }

    static CaptureResult captureResult(int iso, float[] neutral) throws Exception {
        Map<CaptureResult.Key<?>, Object> v = new LinkedHashMap<>();
        v.put(CaptureResult.SENSOR_NEUTRAL_COLOR_POINT, new Rational[] {
                new Rational(Math.round(neutral[0] * 10000), 10000), new Rational(1, 1), new Rational(Math.round(neutral[2] * 10000), 10000)});
        v.put(CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP, shadingMap());
        v.put(CaptureResult.SENSOR_SENSITIVITY, iso);
        v.put(CaptureResult.SENSOR_EXPOSURE_TIME, 8_000_000L);
        CaptureResult result = mock(CaptureResult.class);
        when(result.get(any())).thenAnswer(inv -> v.get(inv.getArgument(0)));
        return result;
    }

    static final int SHADING_ROWS = 13, SHADING_COLS = 17;

    /** Radial lens-shading gain (1 at the centre, about 2.2 in the corners), per Bayer channel. */
    static float shadingGain(double nx, double ny, int channel) {
        double r2 = nx * nx + ny * ny;                   // 0 at centre, 2 in the corners
        double strength = channel == 0 ? 0.62 : channel == 3 ? 0.66 : 0.58;
        return (float) (1.0 + strength * r2 + 0.04 * r2 * r2);
    }

    static LensShadingMap shadingMap() throws Exception {
        float[] g = new float[SHADING_ROWS * SHADING_COLS * 4];
        for (int y = 0; y < SHADING_ROWS; y++) {
            for (int x = 0; x < SHADING_COLS; x++) {
                double nx = 2.0 * x / (SHADING_COLS - 1) - 1, ny = 2.0 * y / (SHADING_ROWS - 1) - 1;
                for (int c = 0; c < 4; c++) g[(y * SHADING_COLS + x) * 4 + c] = shadingGain(nx, ny, c);
            }
        }
        Constructor<LensShadingMap> k = LensShadingMap.class.getDeclaredConstructor(float[].class, int.class, int.class);
        k.setAccessible(true);
        return k.newInstance(g, SHADING_ROWS, SHADING_COLS);
    }

    // ---------------------------------------------------------------- synthetic RAW scenes

    /** White-balanced linear RGB (0..1 of the usable range) of a scene point. */
    interface Scene { double[] rgb(double x, double y); }

    static final double[][] PATCHES = {
            {0.18, 0.12, 0.09}, {0.62, 0.45, 0.36}, {0.17, 0.22, 0.34}, {0.13, 0.17, 0.08}, {0.30, 0.28, 0.48}, {0.25, 0.52, 0.48},
            {0.68, 0.33, 0.07}, {0.12, 0.14, 0.42}, {0.56, 0.17, 0.18}, {0.13, 0.07, 0.17}, {0.44, 0.58, 0.10}, {0.80, 0.55, 0.06},
            {0.06, 0.07, 0.31}, {0.14, 0.36, 0.11}, {0.45, 0.06, 0.07}, {0.88, 0.75, 0.04}, {0.53, 0.18, 0.37}, {0.05, 0.29, 0.43},
            {0.92, 0.92, 0.90}, {0.59, 0.59, 0.59}, {0.36, 0.36, 0.36}, {0.19, 0.19, 0.19}, {0.09, 0.09, 0.09}, {0.03, 0.03, 0.03}};

    static Scene sceneFor(String name) {
        switch (name) {
            case "patches":
                return (x, y) -> {
                    int col = Math.min(5, (int) (x * 6)), row = Math.min(3, (int) (y * 4));
                    double fx = x * 6 - col, fy = y * 4 - row;
                    if (fx < 0.08 || fx > 0.92 || fy < 0.08 || fy > 0.92) return new double[] {0.02, 0.02, 0.02};
                    return PATCHES[row * 6 + col];
                };
            case "ramp":
                return (x, y) -> {
                    double e = Math.pow(2.0, 12.0 * x - 10.0);      // 10 stops below to 2 over clip
                    double hue = 2 * Math.PI * y;
                    return new double[] {e * (0.6 + 0.4 * Math.cos(hue)), e * (0.6 + 0.4 * Math.cos(hue - 2.1)),
                            e * (0.6 + 0.4 * Math.cos(hue + 2.1))};
                };
            case "lowlight":
                return (x, y) -> {
                    double v = 0.012 + 0.010 * Math.sin(9 * x) * Math.cos(7 * y);
                    return new double[] {v * 1.2, v, v * 0.7};
                };
            case "highcontrast":
                return (x, y) -> {
                    double dx = x - 0.72, dy = y - 0.18;
                    if (dx * dx + dy * dy < 0.0025) return new double[] {4, 4, 4};        // clipped sun
                    if (y < 0.55) return new double[] {0.55 + 0.3 * y, 0.70 + 0.2 * y, 0.95};   // sky
                    double t = 0.03 + 0.04 * Math.sin(40 * x) * Math.sin(25 * y);        // dark foreground
                    return new double[] {t * 1.1, t, t * 0.8};
                };
            case "midtones":
                return (x, y) -> {
                    double t = 0.08 + 0.02 * Math.sin(11 * x + 3 * y) * Math.cos(7 * y);   // no highlights
                    return new double[] {t * (1.05 + 0.15 * x), t, t * (0.95 + 0.15 * y)};
                };
            default:
                throw new IllegalArgumentException(name);
        }
    }

    /**
     * RAW16 RGGB frame of a scene: camera RGB times the lens falloff that the shading map undoes,
     * plus seeded noise, quantised between the black and white levels. {@code flip} >= 0 flips
     * the lowest bit of that one pixel.
     */
    static ByteBuffer scene(String name, int flip, int width, int height) {
        Scene s = sceneFor(name);
        Random noise = new Random(0x9C3D_0000L + name.hashCode());
        ByteBuffer raw = ByteBuffer.allocateDirect(width * height * 2).order(ByteOrder.LITTLE_ENDIAN);
        double range = WHITE - BLACK;
        double noiseSigma = name.equals("lowlight") ? 0.012 : 0.004;
        for (int y = 0; y < height; y++) {
            double ny = 2.0 * y / (height - 1) - 1;
            for (int x = 0; x < width; x++) {
                double nx = 2.0 * x / (width - 1) - 1;
                int channel = (y & 1) * 2 + (x & 1);            // 0 R, 1 Gr, 2 Gb, 3 B
                double[] rgb = s.rgb((double) x / width, (double) y / height);
                // Scene colours are white-balanced; the sensor sees them through the illuminant,
                // so a grey reads the as-shot neutral (R 0.52, G 1, B 0.61) before white balance.
                double v = channel == 0 ? rgb[0] * NEUTRAL[0] : channel == 3 ? rgb[2] * NEUTRAL[2] : rgb[1];
                v = v / shadingGain(nx, ny, channel) + noiseSigma * noise.nextGaussian();
                int q = (int) Math.round(BLACK + Math.max(0, Math.min(1, v)) * range);
                if (y * width + x == flip) q ^= 1;
                raw.putShort((short) q);
            }
        }
        raw.rewind();
        return raw;
    }
}
