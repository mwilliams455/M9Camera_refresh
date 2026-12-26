package com.particlesdevs.photoncamera.golden;

import static com.particlesdevs.photoncamera.golden.M9GoldenRenderTest.*;
import static org.junit.Assert.*;
import static org.mockito.Mockito.when;

import android.graphics.Bitmap;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureResult;
import android.util.Pair;
import android.util.Rational;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.HashSet;
import java.util.Map;
import java.util.Random;
import java.util.Set;

import org.json.JSONObject;

/** Final-pixel references from 3.94 with an active noise profile and non-default capture settings. */
public final class M9GoldenLookCases {
    interface Check { void photo(JSONObject diagnostics) throws Exception; }
    /** M9GoldenGpuTest: called with the record of every photo. */
    static Check record;

    static void addHashes(Map<String, String> hashes, Map<String, String> sizes) throws Exception {
        int[] isos = {50, 800, 1600, 2500};
        float[][] neutrals = {{0.52f, 1, 0.61f}, {0.90f, 1, 0.29f},
                {0.42f, 1, 0.78f}, {0.98f, 1, 0.23f}};
        for (int run = 0; run < 6; run++) {
            // Exercise all four Bayer layouts and tile tails, plus both full sensor sizes.
            int cfa = run % 4;
            int width = run == 5 ? W50 : run == 4 ? W : 1154;
            int height = run == 5 ? H50 : run == 4 ? H : 866;
            int iso = isos[cfa];
            float[] neutral = neutrals[cfa];
            ByteBuffer raw = bayer(width, height, cfa, neutral);
            CameraCharacteristics chars = characteristics(width, height);
            when(chars.get(CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT)).thenReturn(cfa);
            CaptureResult result = captureResult(iso);
            // The four per-channel variance pairs activate phase-noise reconstruction.
            @SuppressWarnings("unchecked")
            Pair<Double, Double>[] noise = new Pair[4];
            for (int i = 0; i < noise.length; i++) {
                noise[i] = Pair.create((i + 2) * 0.000003 * iso / 50, (i + 1) * 0.0000008 * iso / 50);
            }
            when(result.get(CaptureResult.SENSOR_NOISE_PROFILE)).thenReturn(noise);
            Rational[] cameraNeutral = new Rational[3];
            for (int i = 0; i < 3; i++) cameraNeutral[i] = new Rational(Math.round(neutral[i] * 10000), 10000);
            when(result.get(CaptureResult.SENSOR_NEUTRAL_COLOR_POINT)).thenReturn(cameraNeutral);

            int[] looks = run < 4 ? new int[] {0, 2, 4} : new int[] {2};
            Set<String> distinct = new HashSet<>();
            for (int look : looks) {
                String key = "m9/noise-w" + width + "-cfa" + cfa + "-iso" + iso + "-look" + look;
                Bitmap bitmap = renderLook(width, height, cfa, raw, chars, result, neutral, 90 * cfa, look);
                try {
                    assertPlausible(key, bitmap);
                    String digest = hash(bitmap);
                    distinct.add(digest);
                    hashes.put(key, digest);
                    sizes.put(key, bitmap.getWidth() + "x" + bitmap.getHeight());
                    System.out.println("M9GOLDENRENDER " + key + " " + sizes.get(key) + " " + digest);
                } finally {
                    bitmap.recycle();
                }
            }
            assertEquals("Selected look settings must give distinct images", looks.length, distinct.size());
        }
    }

    /** A noisy colour ramp extending from near black into sensor clipping. */
    private static ByteBuffer bayer(int width, int height, int cfa, float[] neutral) {
        ByteBuffer raw = ByteBuffer.allocateDirect(width * height * 2).order(ByteOrder.LITTLE_ENDIAN);
        Random rng = new Random(395);
        double[] levels = new double[width];
        for (int x = 0; x < width; x++) levels[x] = Math.pow(2.0, 12.0 * (x & ~1) / width - 10.0);
        for (int y = 0; y < height; y++) {
            double hue = 2.0 * Math.PI * (y & ~1) / height;
            double[] rgb = {0.6 + 0.4 * Math.cos(hue), 0.6 + 0.4 * Math.cos(hue - 2.1),
                    0.6 + 0.4 * Math.cos(hue + 2.1)};
            for (int x = 0; x < width; x++) {
                int phase = ((y & 1) * 2 + (x & 1)) ^ cfa;
                int ch = phase == 0 ? 0 : phase == 3 ? 2 : 1;
                double signal = levels[x] * rgb[ch] * neutral[ch]
                        / shadingGain(2.0 * x / (width - 1) - 1, 2.0 * y / (height - 1) - 1, phase);
                int code = (int) Math.round(BLACK + signal * (WHITE - BLACK) + rng.nextGaussian() * 6);
                raw.putShort((short) Math.max(0, Math.min(WHITE, code)));
            }
        }
        raw.rewind();
        return raw;
    }

    @SuppressWarnings("unchecked")
    private static Bitmap renderLook(int width, int height, int cfa, ByteBuffer raw, CameraCharacteristics chars,
            CaptureResult result, float[] neutral, int rotation, int look) throws Exception {
        Class<?> renderer = Class.forName(COLOUR);
        // Production snapshots these settings before entering the same rendering core called by the golden test.
        Field slot = renderer.getDeclaredField("RENDER_SATURATION");
        slot.setAccessible(true);
        ThreadLocal<Object> state = (ThreadLocal<Object>) slot.get(null);
        Object prior = state.get();
        Constructor<?> settings = Class.forName(COLOUR + "$SaturationState").getDeclaredConstructor(
                int.class, int.class, int.class, boolean.class, int.class);
        settings.setAccessible(true);
        state.set(settings.newInstance(look, look, look, true, 0)); // saturation, contrast, sharpness
        try {
            Object core = method(renderer, "renderNativeSourceProduction1P", 13).invoke(null,
                    raw.duplicate().order(ByteOrder.LITTLE_ENDIAN), width, height, new float[] {BLACK, BLACK, BLACK, BLACK},
                    WHITE, neutral.clone(), rotation, 0.0, chars, result, cfa, null, 1.0);
            Field diagnostics = core.getClass().getDeclaredField("diagnostics");
            diagnostics.setAccessible(true);
            JSONObject photo = (JSONObject) diagnostics.get(core), trial = photo.getJSONObject("colourTrial1C");
            if (record != null) record.photo(photo);
            assertTrue("Phase-noise bypassed", trial.getBoolean("rawNoiseApplied"));
            assertTrue("No RAW samples changed in phase-noise stage", trial.getLong("rawChangedSamples") > 0);
            assertTrue("Chroma preparation bypassed", trial.getBoolean("chromaPreparationInPlace"));
            Field bitmap = core.getClass().getDeclaredField("bitmap");
            bitmap.setAccessible(true);
            return (Bitmap) bitmap.get(core);
        } finally {
            if (prior == null) state.remove();
            else state.set(prior);
        }
    }

    private M9GoldenLookCases() {}
}
