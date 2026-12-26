// M10RONEPASS496: the one-pass photo against the band route's own steps, in one program.
//   exact496 colour N SEED   pixels in single precision (m10rColourFast496.h) against m10r_runs490::run()
//   exact496 photo  N SEED   whole photos through nativeDevelop496 against the bands: demosaic, run(), write()
// Prints what it compared. Fails at the first difference.
// With -DM10R_SKIN506, for 5.06 and later: most photos also take M10RSKINLOOK506's step, on both sides.
#include <android/bitmap.h>
#include <jni.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <type_traits>
#include <vector>
#include "amaze1a/native.h"
#include "m10rBandWrite490.h"
#include "m10rColourFast496.h"
#include "m10rColourTables496.h"

extern "C" jint Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeDevelop496(JNIEnv*, jclass, jlong, jshortArray,
        jshortArray, jshortArray, jdouble, jdoubleArray, jintArray, jdoubleArray, jdoubleArray, jintArray, jintArray, jobject,
        jint, jlongArray);
#ifdef M10R_SKIN506
#include "m10rSkinLook506.h"
extern "C" jint Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeDevelop506(JNIEnv*, jclass, jlong, jshortArray,
        jshortArray, jshortArray, jdouble, jdoubleArray, jintArray, jdoubleArray, jdoubleArray, jintArray, jintArray, jobject,
        jint, jlongArray, jfloatArray);
#endif

struct Picture { AndroidBitmapInfo info; std::vector<uint8_t> bytes; int held; };
extern "C" int AndroidBitmap_getInfo(JNIEnv*, jobject b, AndroidBitmapInfo* i) { *i = reinterpret_cast<Picture*>(b)->info; return 0; }
extern "C" int AndroidBitmap_lockPixels(JNIEnv*, jobject b, void** p) {
    auto* one = reinterpret_cast<Picture*>(b); ++one->held; *p = one->bytes.data(); return 0;
}
extern "C" int AndroidBitmap_unlockPixels(JNIEnv*, jobject b) { --reinterpret_cast<Picture*>(b)->held; return 0; }

namespace {
struct Random {
    uint64_t s;
    uint32_t next() {
        uint64_t z = (s += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return uint32_t((z ^ (z >> 31)) >> 32);
    }
    int below(int n) { return int(next() % uint32_t(n)); }
    double unit() { return next() / 4294967296.0; }
    double between(double a, double b) { return a + (b - a) * unit(); }
    template<class T> T of(std::initializer_list<T> v) { return v.begin()[below(int(v.size()))]; }
};
[[noreturn]] void failed(const char* what, long i) { std::printf("DIFFERENT: %s, case %ld\n", what, i); std::exit(1); }

struct Array { jsize count; void* data; };
template<class T> struct Held : Array {
    explicit Held(std::vector<T>& a) : Array{jsize(a.size()), a.data()} {}
    template<class H> H as() { return reinterpret_cast<H>(static_cast<Array*>(this)); }
};
Array& at(jobject o) { return *reinterpret_cast<Array*>(o); }
template<class T, class H> void get(JNIEnv*, H a, jsize from, jsize n, T* to) {
    if (from < 0 || n < 0 || from > at(a).count - n) failed("read outside a Java array", 0);
    std::copy_n(static_cast<T*>(at(a).data) + from, n, to);
}
struct Jni {
    JNIEnv env{};
    std::remove_const_t<std::remove_pointer_t<decltype(env.functions)>> t{};
    Jni() {
        env.functions = &t;
        t.GetArrayLength = [](JNIEnv*, jarray a) { return at(a).count; };
        t.ExceptionCheck = [](JNIEnv*) -> jboolean { return false; };
        t.GetPrimitiveArrayCritical = [](JNIEnv*, jarray a, jboolean*) { return at(a).data; };
        t.ReleasePrimitiveArrayCritical = [](JNIEnv*, jarray, void*, jint) {};
        t.GetShortArrayRegion = get<jshort, jshortArray>; t.GetIntArrayRegion = get<jint, jintArray>;
        t.GetFloatArrayRegion = get<jfloat, jfloatArray>;
        t.GetDoubleArrayRegion = get<jdouble, jdoubleArray>; t.GetLongArrayRegion = get<jlong, jlongArray>;
        t.SetLongArrayRegion = [](JNIEnv*, jlongArray a, jsize from, jsize n, const jlong* v) {
            if (from < 0 || n < 0 || from > at(a).count - n) failed("write outside a Java array", 0);
            std::copy_n(v, n, static_cast<jlong*>(at(a).data) + from);
        };
    }
} jni;

// Settings like a photo's; kind 1 spreads them far beyond any photo.
struct Setting {
    std::vector<jdouble> src{.62, .30, .05, -.05, .98, .07, .01, .12, .70}, work{1.9, -.7, -.1, -.3, 1.5, -.2, .02, -.45, 1.5},
            out{1.12, -.1, -.02, -.04, 1.09, -.05, .01, -.12, 1.11};
    std::vector<jint> gain, tone = std::vector<jint>(10240), dg = std::vector<jint>(32768);
    double inverse;
    explicit Setting(Random& r, bool far) {
        for (auto* m : {&src, &work, &out}) for (double& v : *m) v = far ? r.between(-3, 3) : v + r.between(-.12, .12);
        if (far && r.below(3) == 0) (r.below(2) ? work : src)[r.below(9)] = 0;
        gain = {far ? 1 + r.below(4000) : 256 + r.below(900), far ? 1 + r.below(900) : 256, far ? 1 + r.below(4000) : 256 + r.below(500)};
        inverse = far ? r.between(1, 60) : r.of({1.0, 1.625, 2.6396484375, r.between(1, 6)});
        const double lift = r.between(0, 1), power = r.between(1.6, 2.6);
        for (int k = 0; k < 10240; ++k) tone[k] = jint(32768 * (1 + lift * (1 - k / 10240.)));
        const int style = r.below(8);
        for (int k = 0; k < 32768; ++k) {
            const double x = std::min(1.0, k / 16383.);
            dg[k] = jint(std::min(16383.0, 16383 * (style == 0 ? 1 - x : style == 1 ? (k / 97 % 2) : std::pow(x, 1 / power))));
        }
    }
};

struct Tables {
    std::vector<double> luma = std::vector<double>(16384);
    std::array<uint8_t, 16384> dg{};
    bool usual;
    explicit Tables(const Setting& s) {
        usual = m10r_tables496::prepareDirectDg(s.dg.data(), dg);
        for (int i = 0; i < 16384; ++i) luma[size_t(i)] = m10r_tables496::mappedLuma(i, s.tone.data());
    }
};

int colourCases(long count, uint64_t seed) {
    constexpr int N = 1 << 16;
    std::vector<uint16_t> rgb(size_t(N) * 3); std::vector<int32_t> a(N), b(N);
    long pixels = 0, asked = 0, refused = 0;
    for (long i = 0; i < count; ++i) {
        Random r{seed * 1000003 + uint64_t(i)};
        const Setting s(r, i % 4 == 3); const Tables t(s);
        const m10r_fast496::Colour fast(s.inverse, s.src.data(), s.gain.data(), s.work.data(), s.out.data(), t.luma.data(), t.dg.data());
        if (!fast.ready()) { ++refused; continue; }
        const int kind = r.below(6); const uint32_t base = r.next();
        for (int k = 0; k < N; ++k) {
            uint32_t v[3];
            for (uint32_t& one : v) one = r.next();
            const uint32_t grey = kind == 1 ? uint32_t(k) : base >> (r.next() % 17);
            for (int c = 0; c < 3; ++c)
                rgb[size_t(k) * 3 + size_t(c)] = uint16_t(kind == 0 ? v[c] : kind == 1 ? grey : kind == 2 ? (grey & 65535) * (900 + v[c] % 200) / 1100
                        : kind == 3 ? v[c] % 900 : kind == 4 ? 65535 - v[c] % 900 : v[c] >> (16 + v[0] % 16));
        }
        m10r_runs490::Clips x, y;
        for (int k = 0; k < N;) {
            const int n = std::min(N - k, i % 5 == 4 ? 1 + r.below(256) : 256);
            if (!m10r_runs490::run(&rgb[size_t(k) * 3], n, s.inverse, s.src.data(), s.gain.data(), s.work.data(), s.out.data(),
                                   t.luma.data(), t.dg.data(), &a[size_t(k)], x)) failed("run() refused what single precision accepts", i);
            int32_t in[3][256];
            for (int j = 0; j < n; ++j) for (int c = 0; c < 3; ++c) in[c][j] = rgb[size_t(k + j) * 3 + size_t(c)];
            asked += fast.run(in[0], in[1], in[2], n, &b[size_t(k)], y);
            k += n;
        }
        if (a != b) failed("colour", i);
        if (std::memcmp(&x, &y, sizeof x) != 0) failed("colour counters", i);
        pixels += N;
    }
    std::printf("colour: %ld million pixels the same, %.2f%% decided in double precision, %ld settings left to the double path\n",
                pixels / 1000000, 100.0 * asked / pixels, refused);
    return 0;
}

int photoCases(long count, uint64_t seed) {
    using namespace m10r_amaze1a;
    long drawn = 0, refusals = 0; int64_t pixels = 0;
    for (long i = 0; i < count; ++i) {
        Random r{seed * 2000003 + uint64_t(i)};
        const int w = i % 12 == 11 ? 1024 + r.below(900) : 64 + r.below(420);
        const int h = r.of({64, 65, 95, 127, 128, 129, 143, 144, 145, 160, 255, 256, 257, 263, 271, 272, 273, 300, 384, 511, 512, 519, 64 + r.below(700)});
        const int cfa = r.below(4), rotation = 90 * r.below(4), workers = 1 + r.below(8);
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
        std::vector<jshort> top(size_t(w) * 48), bottom(size_t(w) * 48), sides(size_t(h) * 96);
        for (auto* edge : {&top, &bottom, &sides}) for (jshort& v : *edge) v = jshort(r.next());
        Setting s(r, i % 9 == 8);
        // What the one pass must leave to the bands.
        const int wrong = i % 10 == 9 ? 1 + r.below(7) : 0;
        if (wrong == 1) s.dg[size_t(r.below(16384))] = r.of({-1, 16384});
        if (wrong == 2) s.out[size_t(r.below(9))] = r.of({std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()});
        if (wrong == 3) top.pop_back();
        if (wrong == 4) sides.push_back(0);
        const bool turned = rotation % 180 != 0;
        const int pw = turned ? h : w, ph = turned ? w : h, pad = r.of({0, 0, 4, 64});
        Picture now{{uint32_t(pw), uint32_t(ph), uint32_t(pw * 4 + pad), ANDROID_BITMAP_FORMAT_RGBA_8888, 0}, {}, 0};
        now.bytes.assign(size_t(now.info.stride) * ph, 0xa7);
        std::vector<uint8_t> was = now.bytes;
        if (wrong == 5) now.info.width++;
        if (wrong == 6) now.info.format = ANDROID_BITMAP_FORMAT_NONE;

        Native native(w, h, cfa, scale, nr, nb, workers);
        Held rawArray(raw); native.raw = rawArray.as<jshortArray>();
        std::vector<jlong> counts(32); for (size_t k = 0; k < counts.size(); ++k) counts[k] = jlong(100 * k + 7);
        const std::vector<jlong> before = counts;
        Held a(top); Held b(bottom); Held c(sides); Held m(s.src); Held g(s.gain); Held k(s.work); Held o(s.out);
        Held t(s.tone); Held d(s.dg); Held n(counts);
#ifdef M10R_SKIN506
        // A matrix like a photo's, and changes that move most pixels, to both sides and into the ends.
        std::vector<jfloat> skin(m10r_skin506::SIZE);
        for (int e = 0; e < 9; ++e) skin[size_t(e)] = float((e % 4 == 0 ? r.between(.8, 2.2) : r.between(-.3, .3)) * s.inverse / 65535);
        const double most = r.of({3000., 30000.});
        for (size_t e = m10r_skin506::HEAD; e < skin.size(); ++e) skin[e] = e % 4 == 3 ? 0 : float(r.between(-most, most));
        if (wrong == 0 && i % 7 == 3) skin.pop_back();
        Held sk(skin);
        const bool plain = i % 5 == 1, unfit = wrong == 0 && i % 7 == 3 && !plain;
        const jint status = !plain ? Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeDevelop506(&jni.env, nullptr,
                reinterpret_cast<jlong>(&native), a.as<jshortArray>(), b.as<jshortArray>(), c.as<jshortArray>(), s.inverse,
                m.as<jdoubleArray>(), g.as<jintArray>(), k.as<jdoubleArray>(), o.as<jdoubleArray>(), t.as<jintArray>(),
                d.as<jintArray>(), reinterpret_cast<jobject>(&now), wrong == 7 ? 45 : rotation, n.as<jlongArray>(),
                unfit && i % 2 ? nullptr : sk.as<jfloatArray>()) :
#else
        constexpr bool unfit = false;
        const jint status =
#endif
                Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeDevelop496(&jni.env, nullptr,
                reinterpret_cast<jlong>(&native), a.as<jshortArray>(), b.as<jshortArray>(), c.as<jshortArray>(), s.inverse,
                m.as<jdoubleArray>(), g.as<jintArray>(), k.as<jdoubleArray>(), o.as<jdoubleArray>(), t.as<jintArray>(),
                d.as<jintArray>(), reinterpret_cast<jobject>(&now), wrong == 7 ? 45 : rotation, n.as<jlongArray>());
        if (now.held != 0) failed("the bitmap stayed locked", i);
        if (wrong || unfit) {
            if (status == 0) failed("a case for the bands was drawn", i);
            if (counts != before) failed("counted although refused", i);
            if (wrong != 2 && now.bytes != was) failed("drew although refused", i);
            ++refusals;
            continue;
        }
        if (status != 0) failed("refused", i);

        const Tables tables(s);
        m10r_runs490::Clips clips;
        Session bands(w, h, cfa, scale, nr, nb, 1 + r.below(4), BandRows, false);
        for (int y0 = 0; y0 < h; y0 += BandRows) {
            const int rows = std::min(BandRows, h - y0);
            std::vector<uint16_t> rgb(size_t(w) * rows * 3); std::vector<int32_t> argb(size_t(w) * rows);
            bands.loadWindowFrom(y0, rows, reinterpret_cast<const uint16_t*>(raw.data()));
            bands.process(y0, rows, rgb.data());
            for (int y = y0; y < y0 + rows; ++y) {
                uint16_t* const row = &rgb[size_t(y - y0) * w * 3];
                if (y < 16) std::memcpy(row, &top[size_t(y) * w * 3], size_t(w) * 6);
                else if (y >= h - 16) std::memcpy(row, &bottom[size_t(y - h + 16) * w * 3], size_t(w) * 6);
                else {
                    std::memcpy(row, &sides[size_t(y) * 96], 96);
                    std::memcpy(row + size_t(w - 16) * 3, &sides[size_t(y) * 96 + 48], 96);
                }
            }
#ifdef M10R_SKIN506
            if (!plain) m10r_skin506::Look(skin.data()).triplets(rgb.data(), int64_t(w) * rows);
#endif
            for (int p = 0; p < w * rows; p += 256)
                if (!m10r_runs490::run(&rgb[size_t(p) * 3], std::min(256, w * rows - p), s.inverse, s.src.data(), s.gain.data(), s.work.data(),
                                       s.out.data(), tables.luma.data(), tables.dg.data(), &argb[size_t(p)], clips)) failed("reference refused", i);
            m10r_bandwrite490::write(argb.data(), w, h, y0, rows, rotation, was.data(), now.info.stride, 1);
        }
        if (now.bytes != was) failed("picture", i);
        for (size_t q = 0; q < counts.size(); ++q) {
            const int64_t more = q < 6 ? clips.v[q] : q == 8 || q == 9 ? int64_t(w) * h : 0;
            if (counts[q] != before[q] + more) failed("counters", i);
        }
        ++drawn; pixels += int64_t(w) * h;
    }
    std::printf("photo: %ld photos (%.1f MP) the same, %ld refused as they should be\n", drawn, pixels / 1e6, refusals);
    return 0;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    const long count = std::atol(argv[2]); const uint64_t seed = uint64_t(std::atoll(argv[3]));
    return std::string(argv[1]) == "colour" ? colourCases(count, seed) : photoCases(count, seed);
}
