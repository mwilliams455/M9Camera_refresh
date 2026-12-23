// M10RRUNS490: one line per case with a digest of everything the case produced. build.sh compiles this
// driver against 4.89 and against the current source; the two reports must be the same text.
//   exact490 [--quick] [raw|demosaic|colour|noise|write]
#include <jni.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <type_traits>
#include <vector>
#include "m10rDetail4A.h"
#ifdef M10RRUNS490
#include "amaze1a/session.h"
#include "m10rBandWrite490.h"
#include "m10rColourRuns490.h"
#endif

#define M10R(name) Java_com_particlesdevs_photoncamera_m10r_##name
#define PREPARE_ARGS jint, jint, jint, jint, jint, jdoubleArray, jint, jfloatArray, jint, jint, jdouble, jint, \
    jshortArray, jdoubleArray, jlongArray, jlongArray, jlongArray
#define TILE_ARGS JNIEnv*, jclass, jshortArray, jint, jdouble, jdoubleArray, jintArray, jdoubleArray, jdoubleArray, \
    jintArray, jintArray, jintArray, jlongArray, jboolean, jboolean, jlongArray
extern "C" {
void M10R(M10RExposureRaw1E_00024Native_prepare)(JNIEnv*, jclass, jbyteArray, PREPARE_ARGS);
void M10R(M10RExposureRaw1E_00024Native_prepareDirect)(JNIEnv*, jclass, jobject, PREPARE_ARGS);
jlong M10R(M10RAmaze1A_nativeOpen)(JNIEnv*, jclass, jshortArray, jint, jint, jint, jdouble, jdouble, jdouble, jint);
void M10R(M10RAmaze1A_nativeReadBand)(JNIEnv*, jclass, jlong, jint, jint, jshortArray);
void M10R(M10RAmaze1A_nativeReadSampledBand)(JNIEnv*, jclass, jlong, jint, jint, jint, jint, jshortArray);
void M10R(M10RAmaze1A_nativeClose)(JNIEnv*, jclass, jlong);
jboolean M10R(M10RColour3I_nativeProcessTile)(TILE_ARGS);
jboolean M10R(M10RSaturationNative_encoded)(TILE_ARGS, jint);
}

namespace {
struct Random {
    uint64_t s;
    uint32_t next() {
        uint64_t z = (s += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return uint32_t((z ^ (z >> 31)) >> 32);
    }
    int below(int n) { return int(next() % uint32_t(n)); }
    double unit() { return next() / 4294967296.0; }
    double between(double a, double b) { return a + (b - a) * unit(); }
    template<class T> T of(std::initializer_list<T> v) { return v.begin()[below(int(v.size()))]; }
};
struct Digest {
    uint64_t h = 1469598103934665603ull;
    void bytes(const void* p, size_t n) {
        const auto* b = static_cast<const uint8_t*>(p);
        for (; n >= 8; b += 8, n -= 8) { uint64_t v; std::memcpy(&v, b, 8); h = (h ^ v) * 1099511628211ull; h ^= h >> 29; }
        for (; n; ++b, --n) h = (h ^ *b) * 1099511628211ull;
    }
    template<class T> void all(const std::vector<T>& v) { bytes(v.data(), v.size() * sizeof(T)); }
    template<class T> void one(T v) { bytes(&v, sizeof v); }
};

// Java arrays and one direct buffer, as the native code sees them.
struct Array { jsize count; void* data; };
template<class T> struct Held : Array {
    std::vector<T>& v;
    explicit Held(std::vector<T>& a) : Array{jsize(a.size()), a.data()}, v(a) {}
    template<class H> H as() { return reinterpret_cast<H>(static_cast<Array*>(this)); }
};
struct Direct { void* address; jlong capacity; };
std::string raised;
Array& at(jobject o) { return *reinterpret_cast<Array*>(o); }
[[noreturn]] void broken(const char* why) { std::fprintf(stderr, "exact490: %s\n", why); std::exit(2); }
template<class T, class H> void get(JNIEnv*, H a, jsize from, jsize n, T* to) {
    if (from < 0 || n < 0 || from > at(a).count - n) broken("read outside a Java array");
    std::copy_n(static_cast<T*>(at(a).data) + from, n, to);
}
template<class T, class H> void set(JNIEnv*, H a, jsize from, jsize n, const T* v) {
    if (from < 0 || n < 0 || from > at(a).count - n) broken("write outside a Java array");
    std::copy_n(v, n, static_cast<T*>(at(a).data) + from);
}
struct Jni {
    JNIEnv env{};
    std::remove_const_t<std::remove_pointer_t<decltype(env.functions)>> t{};
    Jni() {
        env.functions = &t;
        t.GetArrayLength = [](JNIEnv*, jarray a) { return at(a).count; };
        t.NewGlobalRef = [](JNIEnv*, jobject o) { return o; };
        t.DeleteGlobalRef = [](JNIEnv*, jobject) {};
        t.DeleteLocalRef = [](JNIEnv*, jobject) {};
        t.ExceptionCheck = [](JNIEnv*) -> jboolean { return !raised.empty(); };
        t.FindClass = [](JNIEnv*, const char* name) -> jclass { raised = name; return reinterpret_cast<jclass>(1); };
        t.ThrowNew = [](JNIEnv*, jclass, const char* text) -> jint { raised += std::string(": ") + text; return 0; };
        t.GetPrimitiveArrayCritical = [](JNIEnv*, jarray a, jboolean*) { return at(a).data; };
        t.ReleasePrimitiveArrayCritical = [](JNIEnv*, jarray, void*, jint) {};
        t.GetIntArrayElements = [](JNIEnv*, jintArray a, jboolean*) { return static_cast<jint*>(at(a).data); };
        t.ReleaseIntArrayElements = [](JNIEnv*, jintArray, jint*, jint) {};
        t.GetShortArrayElements = [](JNIEnv*, jshortArray a, jboolean*) { return static_cast<jshort*>(at(a).data); };
        t.ReleaseShortArrayElements = [](JNIEnv*, jshortArray, jshort*, jint) {};
        t.GetByteArrayElements = [](JNIEnv*, jbyteArray a, jboolean*) { return static_cast<jbyte*>(at(a).data); };
        t.ReleaseByteArrayElements = [](JNIEnv*, jbyteArray, jbyte*, jint) {};
        t.GetDirectBufferAddress = [](JNIEnv*, jobject o) { return reinterpret_cast<Direct*>(o)->address; };
        t.GetDirectBufferCapacity = [](JNIEnv*, jobject o) { return reinterpret_cast<Direct*>(o)->capacity; };
        t.GetShortArrayRegion = get<jshort, jshortArray>; t.SetShortArrayRegion = set<jshort, jshortArray>;
        t.GetIntArrayRegion = get<jint, jintArray>;       t.GetFloatArrayRegion = get<jfloat, jfloatArray>;
        t.GetLongArrayRegion = get<jlong, jlongArray>;    t.SetLongArrayRegion = set<jlong, jlongArray>;
        t.GetDoubleArrayRegion = get<jdouble, jdoubleArray>; t.SetDoubleArrayRegion = set<jdouble, jdoubleArray>;
    }
} jni;

long cases = 0;
void report(const char* name, int i, const Digest& d) {
    std::printf("%s %d %016llx\n", name, i, static_cast<unsigned long long>(d.h));
    ++cases;
}

void rawCases(int count) {
    for (int i = 0; i < count; ++i) {
        Random r{uint64_t(4900000 + i)};
        const bool large = i % 40 == 39;
        const int w = large ? 2048 : 64 + r.below(500), h = large ? 1536 : 64 + r.below(420), cfa = i % 4;
        const int offset = r.of({0, 0, 2, 6, 128, 7}), stride = w * 2 + r.of({0, 0, 2, 64, 33});
        const int white = r.of({1023, 1023, 4095, 16383, 65535, 65534, 2, 700});
        std::vector<jdouble> black(4);
        const int kind = r.below(5);
        for (double& b : black) b = kind == 0 ? 0 : kind == 1 ? std::min(64.0, white - 1.0)
                : kind == 2 ? r.unit() * white * .5 : kind == 3 ? white - r.unit() * .9 - 1e-3 : std::min(64.25, white - .5);
        std::vector<uint8_t> frame(size_t(offset) + size_t(h - 1) * stride + size_t(w) * 2);
        for (auto& b : frame) b = uint8_t(r.next());
        const int spread = r.below(4);
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            const uint32_t n = r.next();
            int code = spread == 0 ? int(n & 65535) : spread == 1 ? int(n % uint32_t(white + 3))
                    : spread == 2 ? white - 2 + int(n % 5) : int(black[0]) - 3 + int(n % 40);
            code = std::max(0, std::min(65535, code));
            uint8_t* const p = frame.data() + offset + size_t(y) * stride + size_t(x) * 2;
            p[0] = uint8_t(code); p[1] = uint8_t(code >> 8);
        }
        const bool shaded = r.below(4) != 0;
        const int cols = shaded ? r.of({17, 2, 5, 64}) : 0, rows = shaded ? r.of({13, 2, 7, 48}) : 0;
        std::vector<jfloat> gains(size_t(cols) * rows * 4);
        for (float& g : gains) g = r.below(9) == 0 ? 1.f : float(r.between(r.below(3) ? 1.0 : .4, 3.5));
        double most = 1; for (float g : gains) most = std::max(most, double(g));
        std::vector<jshort> out(size_t(w) * h, 0x5a5a); std::vector<jdouble> green(352, -7);
        std::vector<jlong> a(4, -7), b(4, -7), c(4, -7);
        Held bl(black); Held g(gains); Held o(out); Held gr(green); Held ha(a); Held hb(b); Held hc(c);
        const int workers = 1 + r.below(4);
        const jfloatArray gainRef = shaded ? g.as<jfloatArray>() : nullptr;
        raised.clear();
        if (i % 3 == 0) {
            std::vector<jbyte> bytes(frame.begin(), frame.end()); Held by(bytes);
            M10R(M10RExposureRaw1E_00024Native_prepare)(&jni.env, nullptr, by.as<jbyteArray>(), offset, stride, w, h, cfa,
                    bl.as<jdoubleArray>(), white, gainRef, cols, rows, 1 / most, workers, o.as<jshortArray>(),
                    gr.as<jdoubleArray>(), ha.as<jlongArray>(), hb.as<jlongArray>(), hc.as<jlongArray>());
        } else {
            Direct d{frame.data(), jlong(frame.size()) - (i % 50 == 49)};   // sometimes one byte short: refused
#ifdef M10RRUNS490
            const int used = workers * 2;   // 4.90 may use eight
#else
            const int used = workers;
#endif
            M10R(M10RExposureRaw1E_00024Native_prepareDirect)(&jni.env, nullptr, reinterpret_cast<jobject>(&d), offset, stride,
                    w, h, cfa, bl.as<jdoubleArray>(), white, gainRef, cols, rows, 1 / most, used, o.as<jshortArray>(),
                    gr.as<jdoubleArray>(), ha.as<jlongArray>(), hb.as<jlongArray>(), hc.as<jlongArray>());
        }
        Digest d; d.all(out); d.all(green); d.all(a); d.all(b); d.all(c); d.bytes(raised.data(), raised.size());
        report("raw", i, d);
    }
}

void demosaicCases(int count) {
    for (int i = 0; i < count; ++i) {
        Random r{uint64_t(4910000 + i)};
        const int w = i % 9 == 8 ? 1024 : 64 + r.below(420);
        const int h = r.of({64, 65, 255, 256, 257, 263, 271, 272, 300, 384, 511, 512, 519, 64 + r.below(700)}), cfa = i % 4;
        const double scale = r.of({1.0, .25, .3788383277839438, .9}), nr = r.between(.2, 2), nb = r.between(.2, 2);
        std::vector<jshort> raw(size_t(w) * h);
        const int kind = r.below(4), cell = 2 + r.below(9);
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            const uint32_t n = r.next();
            const double wave = .5 + .5 * std::sin(x * .7 + y * .31 * (1 + kind));
            const double v = kind == 0 ? n & 65535 : kind == 1 ? ((x / cell ^ y / cell) & 1 ? 52000 : 900) + int(n % 700)
                    : kind == 2 ? wave * 60000 + n % 900 : (x % 4 < 2 ? 0 : 65535);
            raw[size_t(y) * w + x] = jshort(uint16_t(std::min(65535.0, v)));
        }
        Held a(raw);
        const int workers = 1 + r.below(8);
        Digest d;
        for (const bool sampled : {false, true}) {
            raised.clear();
            const jlong s = M10R(M10RAmaze1A_nativeOpen)(&jni.env, nullptr, a.as<jshortArray>(), w, h, cfa, scale, nr, nb, workers);
            if (!s) broken("the demosaic did not open");
            const int gw = std::min(53, w - 32), gh = std::min(39, h - 32);
            std::vector<jshort> grid(size_t(gw) * gh * 3, 0x1327); Held g(grid);
            for (int top = 0; top < h; top += 256) {
                const int rows = std::min(256, h - top);
                std::vector<jshort> band(size_t(w) * rows * 3 + 5);   // the EA border around the picture must stay
                for (size_t k = 0; k < band.size(); ++k) band[k] = jshort(k * 40503u);
                Held b(band);
                if (sampled) M10R(M10RAmaze1A_nativeReadSampledBand)(&jni.env, nullptr, s, top, rows, gw, gh, g.as<jshortArray>());
                else M10R(M10RAmaze1A_nativeReadBand)(&jni.env, nullptr, s, top, rows, b.as<jshortArray>());
                d.all(band);
            }
            d.all(grid); d.bytes(raised.data(), raised.size());
            raised.clear();   // an out-of-order band is refused, and nothing is written
            std::vector<jshort> band(size_t(w) * 256 * 3, 0x2468); Held b(band);
            if (h >= 256) M10R(M10RAmaze1A_nativeReadBand)(&jni.env, nullptr, s, 0, 256, b.as<jshortArray>());
            d.all(band); d.bytes(raised.data(), raised.size());
            M10R(M10RAmaze1A_nativeClose)(&jni.env, nullptr, s);
        }
        report("demosaic", i, d);
    }
}

void colourCases(int count) {
    for (int i = 0; i < count; ++i) {
        Random r{uint64_t(4920000 + i)};
        const int n = i % 25 == 24 ? 300000 + r.below(9999) : r.of({17, 255, 16383, 16384, 16385, 65535, 65536, 65793, 80001, 131075});
        std::vector<jshort> rgb(size_t(n) * 3); std::vector<jint> argb(size_t(n) + 3, 0x76767676);
        const int kind = r.below(4);
        for (size_t k = 0; k < rgb.size(); ++k) {
            const uint32_t v = r.next();
            rgb[k] = jshort(kind == 0 ? v : kind == 1 ? v % 1200 : kind == 2 ? 65535 - v % 5000 : (k / 3 % 5 == 0 ? 0 : k / 3 % 5 == 1 ? 65535 : v % 30000));
        }
        const bool wild = i % 6 == 5;
        std::vector<jdouble> src = {.62, .30, .05, -.05, .98, .07, .01, .12, .70}, work = {1.9, -.7, -.1, -.3, 1.5, -.2, .02, -.45, 1.5},
                             out = {1.12, -.1, -.02, -.04, 1.09, -.05, .01, -.12, 1.11};
        for (auto* m : {&src, &work, &out}) for (double& v : *m) v += r.between(-.08, .08);
        if (wild) (r.below(2) ? work : out)[r.below(9)] = r.of({1e308, -1e308, std::numeric_limits<double>::quiet_NaN(),
                std::numeric_limits<double>::infinity(), 1e155, 0.0});
        std::vector<jint> gain = {256 + r.below(900), 256, 256 + r.below(500)}, tone(10240), dg(32768);
        const double lift = r.between(0, 1);
        for (int k = 0; k < 10240; ++k) tone[k] = jint(32768 * (1 + lift * (1 - k / 10240.)));
        for (int k = 0; k < 32768; ++k) dg[k] = jint(std::min(16383.0, 16383 * std::pow(std::min(1.0, k / 16383.), 1 / 2.2)));
        if (i % 7 == 6) { dg[r.below(16384)] = -17; dg[r.below(16384)] = 65535; }
        std::vector<jlong> counts(24 + r.below(9)), perf(12);
        for (size_t k = 0; k < counts.size(); ++k) counts[k] = jlong(17 * k + 1);
        Held a(rgb); Held b(argb); Held c(gain); Held t(tone); Held g(dg);
        Held s(src); Held m(work); Held o(out); Held cn(counts); Held p(perf);
        const bool cc1First = r.below(5) != 0; const int word = r.of({-1, -1, -1, 8192, 6041, 11003});
        const double inverse = r.of({1.0, 1.625, 2.6396484375, r.between(1, 6)});
        raised.clear();
        auto call = [&](auto f, auto... more) {
            return f(&jni.env, nullptr, a.as<jshortArray>(), n, inverse, s.as<jdoubleArray>(), c.as<jintArray>(), m.as<jdoubleArray>(),
                     o.as<jdoubleArray>(), t.as<jintArray>(), g.as<jintArray>(), b.as<jintArray>(), cn.as<jlongArray>(),
                     jboolean(cc1First), jboolean(1), p.as<jlongArray>(), more...);
        };
        const bool done = word < 0 ? call(M10R(M10RColour3I_nativeProcessTile)) : call(M10R(M10RSaturationNative_encoded), jint(word));
        Digest d; d.one(done); d.all(argb); d.all(counts); d.one(perf[6]); d.one(perf[8]);
        report("colour", i, d);
    }
}

void noiseCases(int count) {
    namespace detail = m10r_detail4a;
    std::vector<uint16_t> edge(16384);
    for (size_t k = 0; k < edge.size(); ++k) edge[k] = uint16_t(k % 1024);
    for (int i = 0; i < count; ++i) {
        Random r{uint64_t(4930000 + i)};
        const bool large = i % 30 == 29;
        const int w = large ? 1500 + r.below(700) : 5 + r.below(600), h = large ? 900 : 5 + r.below(500);
        const int stride = w * 4 + r.of({0, 0, 4, 13, 64});
        std::vector<uint8_t> picture(size_t(h) * stride);
        const double noise = r.between(0, 14), slope = r.between(0, 255);
        const int base = r.below(256), kind = r.below(3);
        for (int y = 0; y < h; ++y) for (int k = 0; k < stride; ++k) {
            const double scene = kind == 0 ? base : kind == 1 ? base + slope * (k / 4) / w : ((k / 160 + y / 23) & 1 ? 230 : 15);
            picture[size_t(y) * stride + k] = uint8_t(std::max(0.0, std::min(255.0, scene + noise * (r.unit() + r.unit() - 1) * 2)));
        }
        detail::Options o;
        o.threads = 1 + r.below(8);
        o.bandRows = r.of({64, 64, 64, 16, 31, 40, 128, 512});
        o.lumaRadius = r.of({2, 2, 1, 3, 8}); o.chromaRadius = r.of({6, 6, 1, 3, 16});
        o.lumaK = r.between(.2, 2); o.lumaKeep = r.unit(); o.chromaK = r.between(.5, 4);
        o.lumaGate = r.of({0.0, 0.0, 1.5, 1e6}); o.chromaKneeLo = r.of({0.0, 1.5, .4, 1e6}); o.chromaKneeHi = o.chromaKneeLo + r.between(1e-6, 3);
        o.edgeGainWord = r.of({0, 0, -1, 198});
        detail::Stats st;
        const int64_t affected = detail::run(picture.data(), w, h, stride, r.of({160, 640, 1250, 6400}), edge.data(), o, st);
        Digest d; d.all(picture); d.one(affected); d.one(st.affected); d.one(st.coreMin); d.one(st.coreMax);
        d.one(st.lumaNrApplied); d.one(st.chromaNrApplied);
        d.bytes(st.sigmaY, sizeof st.sigmaY); d.bytes(st.sigmaCb, sizeof st.sigmaCb); d.bytes(st.sigmaCr, sizeof st.sigmaCr);
        d.bytes(st.sigmaHp, sizeof st.sigmaHp); d.bytes(st.samplesY, sizeof st.samplesY); d.bytes(st.samplesHp, sizeof st.samplesHp);
        report("noise", i, d);
    }
}

// The band write that 4.89 did in Java: M10RPortraitTile.rotate() or the 180-degree loop, then Bitmap.setPixels().
void javaWrite(const std::vector<jint>& argb, int w, int h, int top, int rows, int rotation, std::vector<uint8_t>& picture, size_t stride) {
    for (int y = 0; y < rows; ++y) for (int x = 0; x < w; ++x) {
        const int row = rotation == 0 ? top + y : rotation == 180 ? h - 1 - top - y : rotation == 90 ? x : w - 1 - x;
        const int column = rotation == 0 ? x : rotation == 180 ? w - 1 - x : rotation == 90 ? h - 1 - top - y : top + y;
        const uint32_t v = uint32_t(argb[size_t(y) * w + x]);
        const uint8_t px[4] = {uint8_t(v >> 16), uint8_t(v >> 8), uint8_t(v), uint8_t(v >> 24)};
        std::memcpy(picture.data() + row * stride + size_t(column) * 4, px, 4);
    }
}
void writeCases(int count) {
    for (int i = 0; i < count; ++i) {
        Random r{uint64_t(4940000 + i)};
        const int w = 1 + r.below(i % 20 == 19 ? 1400 : 200), h = 1 + r.below(600), rotation = 90 * (i % 4), workers = 1 + r.below(8);
        const bool turned = rotation % 180 != 0;
        const size_t stride = size_t(turned ? h : w) * 4 + 4 * size_t(r.of({0, 0, 1, 16}));
        std::vector<uint8_t> picture(stride * (turned ? w : h), 0xa7);
        const int bandRows = r.of({256, 256, 1, 15, 16, 17, 100});
        for (int top = 0; top < h; top += bandRows) {
            const int rows = std::min(bandRows, h - top);
            std::vector<jint> argb(size_t(w) * rows);
            for (jint& v : argb) v = jint(0xff000000u | (r.next() & 0xffffffu));
#ifdef M10RRUNS490
            m10r_bandwrite490::write(argb.data(), w, h, top, rows, rotation, picture.data(), stride, workers);
#else
            (void) workers; javaWrite(argb, w, h, top, rows, rotation, picture, stride);
#endif
        }
        Digest d; d.all(picture); report("write", i, d);
    }
}
#ifdef M10RRUNS490
// The demosaic reads the RAW picture where it is. Before every band, all rows except the ones that
// band adds are overwritten with junk: the input must still equal the one converted row by row from
// the untouched picture, so each row is read once and no other row is read.
int rereadWindows() {
    using m10r_amaze1a::BandRows;
    using m10r_amaze1a::Session;
    int different = 0;
    for (int width : {64, 97, 1024}) for (int height : {64, 256, 257, 271, 300, 512, 527, 1031})
    for (int cfa = 0; cfa < 4; ++cfa) for (int workers : {1, 3, 8}) {
        Random r{uint64_t(4950000 + width * 7 + height)};
        std::vector<uint16_t> raw(size_t(width) * height), frame(raw.size()), scratch;
        for (auto& v : raw) v = uint16_t(r.next());
        Session one(width, height, cfa, .4, .66, .285, 1), direct(width, height, cfa, .4, .66, .285, workers, BandRows, false);
        int had = 0;
        for (int top = 0; top < height; top += BandRows) {
            const int rows = std::min(BandRows, height - top);
            one.loadWindowFor(top, rows, [&](int y, uint16_t* out) {
                std::memcpy(out, raw.data() + size_t(y) * width, size_t(width) * 2);
            }, scratch);
            for (size_t k = 0; k < frame.size(); ++k) frame[k] = uint16_t(~raw[k]);
            std::copy(raw.begin() + size_t(had) * width, raw.begin() + size_t(one.loadedRows) * width, frame.begin() + size_t(had) * width);
            had = one.loadedRows;
            direct.loadWindowFrom(top, rows, frame.data());
            different += one.windowTop != direct.windowTop || one.loadedRows != direct.loadedRows
                    || std::memcmp(one.input.data(), direct.input.data(),
                                   size_t(one.loadedRows - one.windowTop) * width * sizeof(float)) != 0;
            one.nextRow = direct.nextRow = top + rows;   // what process() does after a band
        }
        different += had != height;
    }
    return different;
}
#endif
}  // namespace

int main(int argc, char** argv) {
    bool quick = false; std::string only;
    for (int i = 1; i < argc; ++i) if (std::strcmp(argv[i], "--quick") == 0) quick = true; else only = argv[i];
    const int part = quick ? 8 : 1;
    int different = 0;   // the exact stand-in for v / 65535.0, for every value there is
    int reread = 0;
#ifdef M10RRUNS490
    for (int v = 0; v < 65536; ++v) different += m10r_runs490::unit16(v) != v / 65535.0;
    if (only.empty() || only == "demosaic") reread = rereadWindows();
#endif
    std::printf("division %d reread %d\n", different, reread);
    if (only.empty() || only == "raw") rawCases(1200 / part);
    if (only.empty() || only == "demosaic") demosaicCases(240 / part);
    if (only.empty() || only == "colour") colourCases(600 / part);
    if (only.empty() || only == "noise") noiseCases(900 / part);
    if (only.empty() || only == "write") writeCases(1200 / part);
    std::printf("%ld cases\n", cases);
    return different != 0 || reread != 0;
}
