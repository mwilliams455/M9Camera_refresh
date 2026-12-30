package com.particlesdevs.photoncamera.lens;

import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureResult;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

/** For the golden render checks: a kept match between two lenses, as from two photos of something with strong colours. */
public final class LensMatchGolden526 {
    /** @param sees what the second lens's red, green and blue hold of the first one's, by rows */
    public static AutoCloseable match(CameraCharacteristics first, CaptureResult one, float[] firstWhite, CameraCharacteristics second, CaptureResult two,
            float[] secondWhite, double[] sees) throws Exception {
        LensPicture526 none = new LensPicture526(1, 1, new float[3], new float[1]);
        LensMatchSession526.Shot a = LensMatchSession526.described(none, first, one, firstWhite, 1), b = LensMatchSession526.described(none, second, two, secondWhite, 2);
        List<LensMatcher526.Colour> colours = new ArrayList<>();
        double[] toRaw = com.particlesdevs.photoncamera.m9.preview.M9PreviewMath2A.inverse(a.toXyz);
        // The unit tests' colours: twelve strong hues, six weaker ones and three greys.
        for (double[] xyz : LensMatchWorld526.surfaces()) colours.add(new LensMatcher526.Colour(xyz, LensMatcher526.apply(sees, LensMatcher526.apply(toRaw, xyz)), 30));
        LensMatchSession526.Outcome o = LensMatchSession526.answer(a, b, colours, 400, 1);
        if (o.problem != null) throw new AssertionError("no match: " + o.problem);
        // WIDEKEEPS541: only a telephoto's automatic white is evened out by the match. So this one is of 69 mm beside 23.
        LensMatch526.Lens tele = new LensMatch526.Lens(b.lens.fingerprint, b.lens.model, 69), main = new LensMatch526.Lens(a.lens.fingerprint, a.lens.model, 23);
        // Through its text, as after a restart of the app.
        LensMatch526.Store kept = LensMatch526.Store.read(LensMatch526.Store.NONE.with(tele, main, o.daylight, o.light).text());
        LensMatch526.resetForTest();
        Field store = LensMatch526.class.getDeclaredField("store");
        store.setAccessible(true);
        store.set(null, kept);
        return LensMatch526::resetForTest;
    }
}
