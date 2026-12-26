package com.particlesdevs.photoncamera.golden;

import static org.junit.Assert.*;
import static org.junit.Assume.assumeTrue;

import com.particlesdevs.photoncamera.app.PhotonCamera;
import com.particlesdevs.photoncamera.settings.PreferenceKeys;
import com.particlesdevs.photoncamera.settings.SettingsManager;

import java.io.File;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Map;
import java.util.TreeMap;

import org.json.JSONObject;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;

/**
 * M9BESIDE509: the M9 photos that carry a noise profile, with "RAW noise filter on the GPU" set to GPU. They must be the
 * pinned photos of M9GoldenLookCases, whose noise filter runs on the processor, and must really have taken the other route.
 * Runs only when M9_GOLDEN_GPU is set and M9_GOLDEN_NATIVES holds libraries built with the OpenGL ES filter (run.sh).
 */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, application = android.app.Application.class)
public class M9GoldenGpuTest {
    private final M9GoldenRenderTest app = new M9GoldenRenderTest();

    @Before
    public void installApplication() throws Exception {
        app.installApplication();
        SettingsManager settings = new SettingsManager(RuntimeEnvironment.getApplication());
        settings.set(SettingsManager.SCOPE_GLOBAL, "pref_m9_gpu_noise_test476", "2");
        Field current = PhotonCamera.class.getDeclaredField("sPhotonCamera");
        current.setAccessible(true);
        Field manager = PhotonCamera.class.getDeclaredField("mSettingsManager");
        manager.setAccessible(true);
        manager.set(current.get(null), settings);
    }

    @After
    public void restoreApplication() throws Exception {
        app.restoreApplication();
        M9GoldenLookCases.record = null;
    }

    @Test
    public void theGpuRouteRendersThePinnedPhotos() throws Exception {
        assumeTrue("M9_GOLDEN_GPU not set", System.getenv("M9_GOLDEN_GPU") != null
                && new File(String.valueOf(System.getenv("M9_GOLDEN_NATIVES")), "libm9color.so").isFile());
        assertTrue("OpenCV did not load", org.opencv.android.OpenCVLoader.initLocal());
        int[] together = {0};
        M9GoldenLookCases.record = photo -> {
            JSONObject trial = photo.getJSONObject("colourTrial1C"), noise = photo.getJSONObject("noiseCancel1B");
            JSONObject gpu = trial.getJSONObject("gpuNoise476"), overlap = trial.getJSONObject("overlap492");
            assertEquals(gpu.toString(), "gpu", gpu.getString("engineUsedForPhoto"));
            assertTrue(overlap.toString(), overlap.getBoolean("applied"));
            assertTrue(overlap.toString(), overlap.getJSONObject("steps509").getBoolean("noiseStepFollowedTheDemosaic"));
            assertTrue(noise.toString(), noise.getBoolean("applied") && noise.getBoolean("besideDemosaic509"));
            assertTrue("The noise step changed nothing", noise.getLong("changedChannelSamples") > 0);
            together[0]++;
        };
        Map<String, String> actual = new TreeMap<>();
        M9GoldenLookCases.addHashes(actual, new TreeMap<>());
        assertEquals(14, actual.size());
        assertEquals(14, together[0]);
        JSONObject pinned = new JSONObject(new String(Files.readAllBytes(
                new File(System.getenv("M9_GOLDEN_EXPECTED")).toPath()), StandardCharsets.UTF_8)).getJSONObject("sha256");
        for (Map.Entry<String, String> photo : actual.entrySet())
            assertEquals(photo.getKey(), pinned.getString(photo.getKey()), photo.getValue());
        System.out.println("M9GOLDENRENDER " + actual.size() + " photos through the GPU route, all as pinned");
    }
}
