import com.particlesdevs.photoncamera.control.tracking.TapSelectRetry;

/** 4.09: a tap that cannot lock on its first frame is retried briefly, never indefinitely. */
public final class TapSelectRetryTest {
    static int checks;
    static void ok(boolean cond, String msg) { checks++; if (!cond) throw new AssertionError(msg); }
    public static void main(String[] args) {
        ok(TapSelectRetry.WINDOW_MS == 300, "retry window");
        ok(TapSelectRetry.select(false, false, 0), "first frame selects");
        ok(TapSelectRetry.select(false, false, 2500), "a late first frame still gets one attempt");
        ok(TapSelectRetry.select(false, true, 100), "refused tap retried on the next frame");
        ok(TapSelectRetry.select(false, true, 300), "retry up to the end of the window");
        ok(!TapSelectRetry.select(false, true, 301), "no retry after the window");
        ok(!TapSelectRetry.select(false, true, -1), "clock going backwards never retries");
        ok(!TapSelectRetry.select(true, true, 100), "a locked patch updates, never re-selects");
        ok(!TapSelectRetry.select(true, false, 0), "locked state wins");
        ok(TapSelectRetry.retry(true, 0), "a refused first select waits");
        ok(TapSelectRetry.retry(true, 299), "still inside the window");
        ok(!TapSelectRetry.retry(true, 300), "window closed: the normal loss path runs");
        ok(!TapSelectRetry.retry(false, 100), "a lost lock is never treated as a pending tap");
        ok(!TapSelectRetry.retry(true, -5), "negative elapsed time never waits");
        System.out.println("PASS: " + checks + " M9 4.09 tap retry checks");
    }
}
