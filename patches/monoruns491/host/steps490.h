// The Monochrom photo as separate steps, the way M9R35Renderer runs them when MONORUNS491 declines
// (4.90 ran every photo so): the app's own native code for the native steps, and the Java and OpenCV
// steps written out here line by line. No Android and no JVM: the JNI table below is only what the
// native code calls.
#pragma once
#include <jni.h>
#include <android/bitmap.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <type_traits>
#include <vector>
#define MONO(name) Java_com_particlesdevs_photoncamera_monochrom_render_M9NativeColorCore_##name
extern "C" {
jlong MONO(normalizeRawDirect)(JNIEnv*,jclass,jobject,jint,jint,jint,jfloatArray,jint,jint,jshortArray,jlongArray,jlongArray);
jlong MONO(normalizeRawDirectOriginAware)(JNIEnv*,jclass,jobject,jint,jint,jint,jint,jint,jfloatArray,jint,jint,jshortArray,jlongArray,jlongArray);
jlong MONO(demosaicMhcRggb)(JNIEnv*,jclass,jshortArray,jint,jint,jobject,jint,jfloat,jfloat,jfloat,jboolean,jlongArray);
jlong MONO(demosaicMhcBayer)(JNIEnv*,jclass,jshortArray,jint,jint,jint,jint,jint,jobject,jint,jfloat,jfloat,jfloat,jboolean,jlongArray);
jboolean MONO(renderMonochrome1AWeightedDirectBitmap)(JNIEnv*,jclass,jlong,jint,jint,jint,jobject,jint,jint,jint,jfloat,jfloat,jfloat,jint,jint,jlongArray,jbyteArray,jint,jint);
}
struct Array { jsize count; void* data; };
template<class T> struct Held : Array {
    explicit Held(std::vector<T>& a) : Array{jsize(a.size()), a.data()} {}
    template<class H> H as() { return reinterpret_cast<H>(static_cast<Array*>(this)); }
};
struct Direct { void* address; jlong capacity; };
struct Picture { uint32_t width, height, stride; uint8_t* pixels; };
inline std::string raised;
inline Array& at(jobject o) { return *reinterpret_cast<Array*>(o); }
template<class T, class H> void get(JNIEnv*, H a, jsize from, jsize n, T* to) { std::copy_n(static_cast<T*>(at(a).data) + from, n, to); }
template<class T, class H> void set(JNIEnv*, H a, jsize from, jsize n, const T* v) { std::copy_n(v, n, static_cast<T*>(at(a).data) + from); }
struct Jni {
    JNIEnv env{}; std::remove_const_t<std::remove_pointer_t<decltype(env.functions)>> t{};
    Jni() {
        env.functions = &t;
        t.GetArrayLength = [](JNIEnv*, jarray a) { return at(a).count; };
        t.ExceptionCheck = [](JNIEnv*) -> jboolean { return !raised.empty(); };
        t.DeleteLocalRef = [](JNIEnv*, jobject) {};
        t.FindClass = [](JNIEnv*, const char* name) -> jclass { raised = name; return reinterpret_cast<jclass>(1); };
        t.ThrowNew = [](JNIEnv*, jclass, const char* text) -> jint { raised += std::string(": ") + text; return 0; };
        t.GetPrimitiveArrayCritical = [](JNIEnv*, jarray a, jboolean*) { return at(a).data; };
        t.ReleasePrimitiveArrayCritical = [](JNIEnv*, jarray, void*, jint) {};
        t.GetDirectBufferAddress = [](JNIEnv*, jobject o) { return reinterpret_cast<Direct*>(o)->address; };
        t.GetDirectBufferCapacity = [](JNIEnv*, jobject o) { return reinterpret_cast<Direct*>(o)->capacity; };
        t.SetShortArrayRegion = set<jshort, jshortArray>;
        t.GetFloatArrayRegion = get<jfloat, jfloatArray>; t.GetDoubleArrayRegion = get<jdouble, jdoubleArray>;
        t.GetByteArrayRegion = get<jbyte, jbyteArray>;
        t.SetLongArrayRegion = set<jlong, jlongArray>; t.SetDoubleArrayRegion = set<jdouble, jdoubleArray>;
    }
};
inline Jni jni;
inline double now() { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

struct Scene {
    int w, h, cfa = 0, ox = 0, oy = 0, white = 1023, rotation = 0, workers = 4;
    std::vector<uint8_t> raw; std::vector<float> black;
    std::vector<float> gains; int cols = 0, rows = 0;      // raw Camera2 gain map, 4 channels a cell
    float neutral[3]; float weights[3];
    int selector = 2, iso = 400, cr = 128, cb = 128; std::vector<jbyte> curve;   // empty: standard curve
    bool dng = false; uint32_t pad = 0;                    // extra bytes a bitmap row
};
struct Shot {
    uint32_t bw = 0, bh = 0, stride = 0; std::vector<uint8_t> pixels; std::vector<jlong> hist; jlong clipped = 0;
    long corrected = 0, above = 0, post = 0; double minGain = 0, maxGain = 0; std::vector<jlong> sharp;
    std::vector<jshort> plane; long neg = 0, aboveWhite = 0, channelClip = 0; double maxSource = 0;
    std::vector<std::pair<const char*, double>> ms;
};
// M9CfaResolver.lensShadingChannelAt
int shadingChannel(int x, int y, int cfa, int ox, int oy);

/** applyNativeProspectiveGainMap(Bayer), as Java runs it for Monochrom: serial, float map, double sums. */
inline bool shade(const Scene& s, std::vector<jshort>& norm, Shot& o) {
    double lo = INFINITY, hi = -INFINITY; for (float g : s.gains) { lo = std::min(lo, double(g)); hi = std::max(hi, double(g)); }
    const double xs = s.w > 1 ? (s.cols - 1.0) / (s.w - 1.0) : 0, ys = s.h > 1 ? (s.rows - 1.0) / (s.h - 1.0) : 0;
    std::vector<int> l(s.w), u(s.w); std::vector<double> f(s.w);
    for (int x = 0; x < s.w; ++x) { const double gx = x * xs; l[x] = int(std::floor(gx)); u[x] = std::min(s.cols - 1, l[x] + 1); f[x] = gx - l[x]; }
    for (int y = 0; y < s.h; ++y) {
        const double gy = y * ys; const int y0 = int(std::floor(gy)), y1 = std::min(s.rows - 1, y0 + 1); const double fy = gy - y0;
        for (int x = 0; x < s.w; ++x) {
            const int x0 = l[x], x1 = u[x], p = shadingChannel(x, y, s.cfa, s.ox, s.oy); const double fx = f[x];
            const float a = s.gains[(y0 * s.cols + x0) * 4 + p], b = s.gains[(y0 * s.cols + x1) * 4 + p], c = s.gains[(y1 * s.cols + x0) * 4 + p], d = s.gains[(y1 * s.cols + x1) * 4 + p];
            const float ab = b - a, cd = d - c; const double g0 = double(a) + fx * double(ab), g1 = double(c) + fx * double(cd), gain = g0 + fy * (g1 - g0);
            jshort& n = norm[size_t(y) * s.w + x];
            const double lin = (uint16_t(n) / 65535.0) * gain; if (lin > 1) ++o.above;
            double r = lin / hi; if (r < -1e-12 || r > 1.0 + 1e-12) ++o.post;
            r = std::max(0.0, std::min(1.0, r)); n = jshort(uint16_t(int(std::floor(r * 65535.0 + .5)) & 0xffff)); ++o.corrected;
        }
    }
    o.minGain = lo; o.maxGain = hi; return o.post == 0;
}
/** MonoLinearPlane1A.create. */
inline void plane(const Scene& s, const std::vector<uint16_t>& rgb, double scale, Shot& o) {
    double positive = 0; for (float v : s.weights) positive += std::max(0.f, v);
    const double divisor = std::max(1.0, positive); const int rot = ((s.rotation % 360) + 360) % 360;
    const int ow = rot == 90 || rot == 270 ? s.h : s.w; o.plane.assign(size_t(s.w) * s.h, 0);
    for (int y = 0; y < s.h; ++y) for (int x = 0; x < s.w; ++x) {
        const uint16_t* c = rgb.data() + (size_t(y) * s.w + x) * 3; const int r = c[0], g = c[1], b = c[2];
        if (r == 65535 || g == 65535 || b == 65535) ++o.channelClip;
        const double v = double(s.weights[0]) * r + double(s.weights[1]) * g + double(s.weights[2]) * b; if (v < 0) ++o.neg;
        const double source = std::max(0.0, v) * scale / 65535.0; if (source > 1) ++o.aboveWhite; o.maxSource = std::max(o.maxSource, source);
        const int64_t q = std::llround(std::max(0.0, v) / divisor); // Math.round: halves up
        int dx = x, dy = y; if (rot == 90) { dx = s.h - 1 - y; dy = x; } else if (rot == 180) { dx = s.w - 1 - x; dy = s.h - 1 - y; } else if (rot == 270) { dx = y; dy = s.w - 1 - x; }
        o.plane[size_t(dy) * ow + dx] = jshort(q);
    }
}
inline Shot oldRoute(const Scene& s) {
    Shot o; const int pixels = s.w * s.h; std::vector<jshort> norm(pixels); o.hist.assign(size_t(4) * s.white, 0); std::vector<jlong> st(3), ds(2);
    Direct raw{const_cast<uint8_t*>(s.raw.data()), jlong(s.raw.size())}; auto black = s.black; Held hb(black); Held hn(norm); Held hh(o.hist); Held hs(st); Held hd(ds);
    raised.clear(); double t = now(); auto lap = [&](const char* n) { const double u = now(); o.ms.push_back({n, u - t}); t = u; };
    const int nw = std::min(s.workers, 4);
    o.clipped = s.ox || s.oy ? MONO(normalizeRawDirectOriginAware)(&jni.env, nullptr, reinterpret_cast<jobject>(&raw), pixels, s.w, s.h, s.ox, s.oy, hb.as<jfloatArray>(), s.white, nw, hn.as<jshortArray>(), hh.as<jlongArray>(), hs.as<jlongArray>())
        : MONO(normalizeRawDirect)(&jni.env, nullptr, reinterpret_cast<jobject>(&raw), pixels, s.w, s.h, hb.as<jfloatArray>(), s.white, nw, hn.as<jshortArray>(), hh.as<jlongArray>(), hs.as<jlongArray>());
    lap("RAW scaling"); shade(s, norm, o); lap("lens shading (Java, 1 core)");
    std::vector<uint16_t> rgb(size_t(pixels) * 3); Direct out{rgb.data(), jlong(rgb.size() * 2)}; t = now();
    if (s.cfa == 0 && !s.ox && !s.oy) MONO(demosaicMhcRggb)(&jni.env, nullptr, hn.as<jshortArray>(), s.w, s.h, reinterpret_cast<jobject>(&out), s.workers, s.neutral[0], s.neutral[1], s.neutral[2], 1, hd.as<jlongArray>());
    else MONO(demosaicMhcBayer)(&jni.env, nullptr, hn.as<jshortArray>(), s.w, s.h, s.cfa, s.ox, s.oy, reinterpret_cast<jobject>(&out), s.workers, s.neutral[0], s.neutral[1], s.neutral[2], 1, hd.as<jlongArray>());
    lap("demosaic"); if (s.dng) { plane(s, rgb, o.maxGain, o); lap("grey copy for the DNG (Java, 1 core)"); }
    if (std::abs(o.maxGain - 1.0) > 1e-12) { const float a = float(o.maxGain); for (uint16_t& v : rgb) v = uint16_t(std::min(65535.f, std::nearbyintf(float(v) * a))); } lap("rescale (1 core)");
    const int rot = ((s.rotation % 360) + 360) % 360; o.bw = rot == 90 || rot == 270 ? s.h : s.w; o.bh = rot == 90 || rot == 270 ? s.w : s.h; o.stride = o.bw * 4 + s.pad;
    o.pixels.assign(size_t(o.stride) * o.bh, 0x5a); Picture pic{o.bw, o.bh, o.stride, o.pixels.data()}; o.sharp.assign(9, -7); Held hsh(o.sharp); auto curve = s.curve; Held hc(curve); t = now();
    MONO(renderMonochrome1AWeightedDirectBitmap)(&jni.env, nullptr, jlong(rgb.data()), pixels, s.w, s.h, reinterpret_cast<jobject>(&pic), s.rotation, s.workers, 0, s.weights[0], s.weights[1], s.weights[2], s.selector, s.iso, hsh.as<jlongArray>(), s.curve.empty() ? nullptr : hc.as<jbyteArray>(), s.cr, s.cb);
    lap("grey, sharpening, tone, write"); o.sharp[8] = 0; return o;
}

extern "C" jint MONO(renderMonochromeRuns491)(JNIEnv*,jclass,jobject,jint,jint,jint,jint,jint,jfloatArray,jint,jfloatArray,jint,jint,jdouble,jfloat,jfloat,jfloat,jfloat,jfloat,jfloat,jint,jint,jbyteArray,jint,jint,jobject,jint,jint,jshortArray,jdouble,jlongArray,jlongArray,jdoubleArray,jlongArray);
inline Shot newRoute(const Scene& s, int* status) {
    Shot o; o.hist.assign(size_t(4) * s.white, -7); std::vector<jlong> counts(7, -7); std::vector<jdouble> most(1, -7); o.sharp.assign(9, -7);
    Direct raw{const_cast<uint8_t*>(s.raw.data()), jlong(s.raw.size())}; auto black = s.black; auto gains = s.gains; auto curve = s.curve;
    double lo = INFINITY, hi = -INFINITY; for (float g : s.gains) { lo = std::min(lo, double(g)); hi = std::max(hi, double(g)); }
    double positive = 0; for (float v : s.weights) positive += std::max(0.f, v);
    const int rot = ((s.rotation % 360) + 360) % 360; o.bw = rot == 90 || rot == 270 ? s.h : s.w; o.bh = rot == 90 || rot == 270 ? s.w : s.h; o.stride = o.bw * 4 + s.pad;
    o.pixels.assign(size_t(o.stride) * o.bh, 0x5a); Picture pic{o.bw, o.bh, o.stride, o.pixels.data()}; if (s.dng) o.plane.assign(size_t(s.w) * s.h, 0x2b2b);
    Held hb(black); Held hg(gains); Held hc(curve); Held hh(o.hist); Held hn(counts); Held hm(most); Held hs(o.sharp); Held hp(o.plane); raised.clear();
    const double t = now();
    *status = MONO(renderMonochromeRuns491)(&jni.env, nullptr, reinterpret_cast<jobject>(&raw), s.w, s.h, s.cfa, s.ox, s.oy, hb.as<jfloatArray>(), s.white, hg.as<jfloatArray>(), s.cols, s.rows, hi,
        s.neutral[0], s.neutral[1], s.neutral[2], s.weights[0], s.weights[1], s.weights[2], s.selector, s.iso, s.curve.empty() ? nullptr : hc.as<jbyteArray>(), s.cr, s.cb, reinterpret_cast<jobject>(&pic), s.rotation, s.workers,
        s.dng ? hp.as<jshortArray>() : nullptr, std::max(1.0, positive), hh.as<jlongArray>(), hn.as<jlongArray>(), hm.as<jdoubleArray>(), hs.as<jlongArray>());
    o.ms.push_back({"one pass", now() - t}); o.minGain = lo; o.maxGain = hi; o.clipped = counts[0]; o.above = long(counts[1]); o.corrected = long(s.w) * s.h;
    if (s.dng) { o.neg = long(counts[4]); o.aboveWhite = long(counts[5]); o.channelClip = long(counts[6]); o.maxSource = most[0]; } o.sharp[8] = 0; return o;
}
/** What differs, or an empty text. */
inline std::string difference(const Shot& a, const Shot& b) {
    char t[200];
    for (size_t i = 0; i < a.pixels.size(); ++i) if (a.pixels[i] != b.pixels[i]) { snprintf(t, sizeof t, "picture byte %zu (row %zu, x %zu): %d %d", i, i / a.stride, i % a.stride / 4, a.pixels[i], b.pixels[i]); return t; }
    if (a.plane != b.plane) return "grey plane"; if (a.hist != b.hist) return "histogram"; if (a.clipped != b.clipped) return "clipped"; if (a.above != b.above) return "above nominal";
    if (a.neg != b.neg || a.aboveWhite != b.aboveWhite || a.channelClip != b.channelClip) return "plane counts"; if (memcmp(&a.maxSource, &b.maxSource, 8)) { snprintf(t, sizeof t, "plane maximum %.17g %.17g", a.maxSource, b.maxSource); return t; }
    if (a.sharp != b.sharp) return "sharpening counts"; if (a.pixels.size() != b.pixels.size()) return "size"; return "";
}
