import com.particlesdevs.photoncamera.control.tracking.PatchTracker;
import java.util.Random;

/** 4.09 tap tracking: colour, plain objects, AF-hunt blur, drift during a hold, look-alikes. */
public final class PatchTracker409Test {
    static int checks;
    static void ok(boolean cond, String msg) { checks++; if (!cond) throw new AssertionError(msg); }
    static final int W = 192, H = 256;
    static int rgb(int r, int g, int b) {
        return 0xff000000 | (clip(r) << 16) | (clip(g) << 8) | clip(b);
    }
    static int clip(int v) { return Math.max(0, Math.min(255, v)); }
    static int grey(int v) { return rgb(v, v, v); }

    /** Flat grey with mild sensor-like noise. */
    static int[] background(long seed, int level, int noise) {
        int[] a = new int[W * H];
        Random n = new Random(seed);
        for (int i = 0; i < a.length; i++) a[i] = grey(level + n.nextInt(2 * noise + 1) - noise);
        return a;
    }
    /** Random-texture scene: every location is distinct. */
    static int[] texture(long seed) {
        int[] a = new int[W * H];
        Random n = new Random(seed);
        int[] small = new int[(W / 3 + 2) * (H / 3 + 2)];
        for (int i = 0; i < small.length; i++) small[i] = 40 + n.nextInt(170);
        int sw = W / 3 + 2;
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) a[y * W + x] = grey(small[(y / 3) * sw + x / 3]);
        return a;
    }
    static int[] shift(int[] src, int dx, int dy) {
        int[] out = new int[W * H];
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            int sx = Math.max(0, Math.min(W - 1, x - dx)), sy = Math.max(0, Math.min(H - 1, y - dy));
            out[y * W + x] = src[sy * W + sx];
        }
        return out;
    }
    static void disk(int[] a, int cx, int cy, int radius, int color) {
        for (int y = cy - radius; y <= cy + radius; y++) for (int x = cx - radius; x <= cx + radius; x++)
            if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= radius * radius) a[y * W + x] = color;
    }
    static void rect(int[] a, int cx, int cy, int halfW, int halfH, int color) {
        for (int y = cy - halfH; y <= cy + halfH; y++) for (int x = cx - halfW; x <= cx + halfW; x++) a[y * W + x] = color;
    }
    /** Separable box blur of the given radius, per channel. */
    static int[] blur(int[] src, int radius) {
        int[] tmp = new int[W * H], out = new int[W * H];
        for (int pass = 0; pass < 2; pass++) {
            int[] in = pass == 0 ? src : tmp, dst = pass == 0 ? tmp : out;
            for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
                int r = 0, g = 0, b = 0, n = 0;
                for (int k = -radius; k <= radius; k++) {
                    int xx = pass == 0 ? Math.max(0, Math.min(W - 1, x + k)) : x;
                    int yy = pass == 1 ? Math.max(0, Math.min(H - 1, y + k)) : y;
                    int p = in[yy * W + xx];
                    r += (p >> 16) & 255; g += (p >> 8) & 255; b += p & 255; n++;
                }
                dst[y * W + x] = rgb(r / n, g / n, b / n);
            }
        }
        return out;
    }
    static float px(PatchTracker.Result r) { return r.x * W - .5f; }
    static float py(PatchTracker.Result r) { return r.y * H - .5f; }
    static boolean near(PatchTracker.Result r, int x, int y, float tolerance) {
        return Math.abs(px(r) - x) <= tolerance && Math.abs(py(r) - y) <= tolerance;
    }

    /** A red object exactly as bright as its grey surroundings is still tracked by colour. */
    static void testColourOnlyObject() {
        int y0 = (77 * 200 + 150 * 90 + 29 * 120) >> 8;
        int[] scene = background(5, y0, 2);
        disk(scene, 90, 120, 16, rgb(200, 90, 120));
        PatchTracker t = new PatchTracker();
        PatchTracker.Result a = t.select(scene, W, H, 90.5f / W, 120.5f / H, 1000);
        ok(a.tracking, "equal-brightness coloured object accepted");
        ok(a.scale > 1f, "plain interior is tracked with a larger patch that includes its outline");
        for (int i = 1; i <= 5; i++) {
            PatchTracker.Result r = t.update(shift(scene, 4 * i, -3 * i), W, H, 1000 + 100 * i);
            ok(r.tracking && near(r, 90 + 4 * i, 120 - 3 * i, 2), "coloured object followed, frame " + i);
        }
    }

    /** A plain object on a plain background is followed by its outline. */
    static void testPlainObjectByOutline() {
        int[] scene = background(7, 90, 2);
        rect(scene, 100, 140, 22, 15, grey(170));
        PatchTracker t = new PatchTracker();
        PatchTracker.Result a = t.select(scene, W, H, 100.5f / W, 140.5f / H, 1000);
        ok(a.tracking && a.scale > 1f, "plain object accepted with an outline-sized patch");
        for (int i = 1; i <= 5; i++) {
            PatchTracker.Result r = t.update(shift(scene, -5 * i, 2 * i), W, H, 1000 + 100 * i);
            ok(r.tracking && near(r, 100 - 5 * i, 140 + 2 * i, 2), "plain object followed, frame " + i);
        }
        PatchTracker blank = new PatchTracker();
        ok(!blank.select(background(9, 128, 0), W, H, .5f, .5f, 1000).tracking, "a blank frame is still refused");
    }

    /** An AF hunt blurs the frame while the phone moves; the lock survives and stays on target. */
    static void testAfHuntBlur() {
        int[] scene = texture(11);
        PatchTracker t = new PatchTracker();
        ok(t.select(scene, W, H, 96.5f / W, 128.5f / H, 1000).tracking, "textured spot acquired");
        int[] radius = {1, 2, 3, 3, 2, 1, 0, 0};
        for (int i = 1; i <= radius.length; i++) {
            int[] frame = shift(scene, 3 * i, 2 * i);
            if (radius[i - 1] > 0) frame = blur(frame, radius[i - 1]);
            PatchTracker.Result r = t.update(frame, W, H, 1000 + 100 * i);
            ok(r.tracking || r.holding, "blurred frame " + i + " does not retire the target");
            if (r.tracking) ok(near(r, 96 + 3 * i, 128 + 2 * i, 2), "published position on target, frame " + i);
            if (i >= radius.length - 1) ok(r.tracking, "sharp frames track again, frame " + i);
        }
    }

    /** During a hold the search window follows the subject, so it can drift past the window. */
    static void testHoldFollowsDrift() {
        int[] scene = texture(13);
        PatchTracker t = new PatchTracker();
        ok(t.select(scene, W, H, 70.5f / W, 128.5f / H, 1000).tracking, "acquired before drift");
        int dx = 0, frames = 0;
        PatchTracker.Result r = null;
        boolean held = false;
        for (int i = 1; i <= 8; i++) {
            dx += 7;
            int[] frame = shift(scene, dx, 0);
            // Two noisy look-alikes of the target flank it for the first five frames: matches are
            // not unique, so the tracker holds while the subject drifts 35 px.
            if (i <= 5) for (int side : new int[]{-1, 1}) lookAlike(frame, 70 + dx, 128, 70 + dx + side * 21, 128, 10, i * 7L + side);
            r = t.update(frame, W, H, 1000 + 100 * i);
            if (i <= 5) { ok(!r.tracking, "ambiguous frame " + i + " does not move the AF region"); held |= r.holding; }
            frames = i;
            if (r.tracking) break;
        }
        ok(held, "ambiguous frames hold");
        ok(r != null && r.tracking && near(r, 70 + dx, 128, 2), "recovered on the subject after drifting " + dx + " px");
        ok(frames <= 7, "recovery within two clear frames");
    }
    /** A copy of a block with uniform noise added: similar, but slightly worse than the original. */
    static void lookAlike(int[] a, int sx, int sy, int dx, int dy, int half, long seed) {
        Random n = new Random(seed);
        copy(a, sx, sy, dx, dy, half);
        for (int y = -half; y <= half; y++) for (int x = -half; x <= half; x++) {
            int k = (dy + y) * W + dx + x;
            a[k] = grey((a[k] & 255) + n.nextInt(57) - 28);
        }
    }
    static void copy(int[] a, int sx, int sy, int dx, int dy, int half) {
        int[] block = new int[(2 * half + 1) * (2 * half + 1)];
        int n = 0;
        for (int y = -half; y <= half; y++) for (int x = -half; x <= half; x++) block[n++] = a[(sy + y) * W + sx + x];
        n = 0;
        for (int y = -half; y <= half; y++) for (int x = -half; x <= half; x++) a[(dy + y) * W + dx + x] = block[n++];
    }

    /** An identical object inside the search window is never taken; the original is recovered. */
    static void testIdenticalCopyNotStolen() {
        int[] scene = background(17, 100, 2);
        int[] patch = texture(19);
        for (int y = -7; y <= 7; y++) for (int x = -7; x <= 7; x++) scene[(120 + y) * W + 90 + x] = patch[(128 + y) * W + 96 + x];
        PatchTracker t = new PatchTracker();
        ok(t.select(scene, W, H, 90.5f / W, 120.5f / H, 1000).tracking, "isolated object acquired");
        int[] twin = scene.clone();
        copy(twin, 90, 120, 108, 120, 7);
        for (int i = 1; i <= 4; i++) {
            PatchTracker.Result r = t.update(twin, W, H, 1000 + 100 * i);
            ok(!r.tracking, "identical look-alike 18 px away never publishes, frame " + i);
            ok(!near(r, 108, 120, 6), "never reports the look-alike's position, frame " + i);
        }
        t.update(scene, W, H, 1500);
        PatchTracker.Result back = t.update(scene, W, H, 1600);
        ok(back.tracking && near(back, 90, 120, 1), "original recovered once the look-alike leaves");
        // Tapping one twin: refused, or locked on the tapped twin with a patch wide enough to
        // include its neighbour, which tells the two apart.
        PatchTracker.Result tap = new PatchTracker().select(twin, W, H, 90.5f / W, 120.5f / H, 2000);
        ok(!tap.tracking || (near(tap, 90, 120, 1) && tap.scale > 1f), "a tapped twin is never confused with the other");
    }

    /** Repeating patterns are refused at every patch size. */
    static void testRepeatingPatternsRefused() {
        int[] stripes = new int[W * H], checks = new int[W * H];
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            stripes[y * W + x] = (x / 5) % 2 == 0 ? grey(230) : grey(30);
            checks[y * W + x] = ((x / 4) + (y / 4)) % 2 == 0 ? rgb(200, 60, 60) : rgb(60, 60, 200);
        }
        ok(!new PatchTracker().select(stripes, W, H, .5f, .5f, 1000).tracking, "stripes refused");
        ok(!new PatchTracker().select(checks, W, H, .5f, .5f, 1000).tracking, "colour checkerboard refused");
    }

    /** Slowly changing appearance is followed; a different object fading in is not. */
    static void testGradualChangeAndIdentityGuard() {
        int[] a = texture(23), b = texture(29);
        PatchTracker t = new PatchTracker();
        ok(t.select(a, W, H, 96.5f / W, 128.5f / H, 1000).tracking, "acquired before fade");
        boolean released = false;
        for (int i = 1; i <= 20; i++) {
            float mix = i / 20f;
            int[] frame = new int[W * H];
            for (int k = 0; k < frame.length; k++) {
                int va = a[k] & 255, vb = b[k] & 255;
                frame[k] = grey(Math.round((1 - mix) * va + mix * vb));
            }
            PatchTracker.Result r = t.update(frame, W, H, 1000 + 100 * i);
            if (r.tracking) ok(near(r, 96, 128, 2) && !released, "while tracked the position stays put, step " + i);
            else released = true;
        }
        ok(released, "a different object replacing the target is not followed to the end");
        PatchTracker.Result end = t.update(b, W, H, 3200);
        ok(!end.tracking, "the replacement never becomes the target");
    }

    /** Fast steady motion beyond the plain search radius is followed with the predicted centre. */
    static void testSteadyFastMotion() {
        int[] scene = texture(31);
        PatchTracker t = new PatchTracker();
        ok(t.select(scene, W, H, 40.5f / W, 128.5f / H, 1000).tracking, "acquired before pan");
        for (int i = 1; i <= 5; i++) {
            PatchTracker.Result r = t.update(shift(scene, 18 * i, 0), W, H, 1000 + 100 * i);
            ok(r.tracking && near(r, 40 + 18 * i, 128, 2), "fast pan followed, frame " + i);
        }
        PatchTracker.Result r = t.update(shift(scene, 90 + 28, 0), W, H, 1600);
        ok(r.tracking && near(r, 40 + 118, 128, 2), "28 px step followed thanks to the predicted centre");
    }

    public static void main(String[] args) {
        ok(PatchTracker.REVISION.equals("FOCUSTRACK409"), "revision");
        ok(PatchTracker.MAX_OCCLUSION_MS == 850, "hold limit unchanged");
        testColourOnlyObject();
        testPlainObjectByOutline();
        testAfHuntBlur();
        testHoldFollowsDrift();
        testIdenticalCopyNotStolen();
        testRepeatingPatternsRefused();
        testGradualChangeAndIdentityGuard();
        testSteadyFastMotion();
        System.out.println("PASS: " + checks + " M9 4.09 tap tracking checks");
    }
}
