// Synthetic differential fixtures for the production AMaZE and photographic colour JNI entry points.
// Each build runs in a fresh process. The caller compares complete outputs, including untouched borders.
#include <jni.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>
#include <vector>

#define AMAZE(method) Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_##method
#define COLOUR Java_com_particlesdevs_photoncamera_m10r_M10RColour3I_nativeProcessTile
#define SATURATION Java_com_particlesdevs_photoncamera_m10r_M10RSaturationNative_encoded
#define TILE_ARGS JNIEnv*, jclass, jshortArray, jint, jdouble, jdoubleArray, jintArray, jdoubleArray, \
    jdoubleArray, jintArray, jintArray, jintArray, jlongArray, jboolean, jboolean, jlongArray
extern "C" {
jlong AMAZE(nativeOpen)(JNIEnv*, jclass, jshortArray, jint, jint, jint, jdouble, jdouble, jdouble, jint);
void AMAZE(nativeReadBand)(JNIEnv*, jclass, jlong, jint, jint, jshortArray);
void AMAZE(nativeReadSampledBand)(JNIEnv*, jclass, jlong, jint, jint, jint, jint, jshortArray);
void AMAZE(nativeClose)(JNIEnv*, jclass, jlong);
jboolean COLOUR(TILE_ARGS);
jboolean SATURATION(TILE_ARGS, jint);
}

static void fail(const char* message) { std::fprintf(stderr, "%s\n", message); std::exit(2); }

struct ArrayView {
    jsize count;
    void* data;
    template<class T> explicit ArrayView(std::vector<T>& a)
        : count(static_cast<jsize>(a.size())), data(a.data()) {}
    template<class Handle> Handle as() { return reinterpret_cast<Handle>(this); }
};
static ArrayView& view(jarray a) { return *reinterpret_cast<ArrayView*>(a); }

template<class T, class Handle>
static void getRegion(JNIEnv*, Handle a, jsize start, jsize count, T* dst) {
    if (start < 0 || count < 0 || start > view(a).count - count) fail("JNI read out of bounds");
    std::copy_n(static_cast<T*>(view(a).data) + start, count, dst);
}
template<class T, class Handle>
static void setRegion(JNIEnv*, Handle a, jsize start, jsize count, const T* src) {
    if (start < 0 || count < 0 || start > view(a).count - count) fail("JNI write out of bounds");
    std::copy_n(src, count, static_cast<T*>(view(a).data) + start);
}

struct TestEnv {
    JNIEnv jni{};
    std::remove_const_t<std::remove_pointer_t<decltype(jni.functions)>> table{};
    TestEnv() {
        jni.functions = &table;
        table.GetArrayLength = [](JNIEnv*, jarray a) { return view(a).count; };
        table.NewGlobalRef = [](JNIEnv*, jobject a) { return a; };
        table.DeleteGlobalRef = [](JNIEnv*, jobject) {};
        table.ExceptionCheck = [](JNIEnv*) -> jboolean { return JNI_FALSE; };
        table.FindClass = [](JNIEnv*, const char* c) -> jclass { fail(c); return nullptr; };
        table.GetPrimitiveArrayCritical = [](JNIEnv*, jarray a, jboolean*) { return view(a).data; };
        table.ReleasePrimitiveArrayCritical = [](JNIEnv*, jarray, void*, jint) {};
        table.GetIntArrayElements = [](JNIEnv*, jintArray a, jboolean*) { return static_cast<jint*>(view(a).data); };
        table.ReleaseIntArrayElements = [](JNIEnv*, jintArray, jint*, jint) {};
        table.GetShortArrayRegion = getRegion<jshort, jshortArray>;
        table.GetIntArrayRegion = getRegion<jint, jintArray>;
        table.GetLongArrayRegion = getRegion<jlong, jlongArray>;
        table.GetDoubleArrayRegion = getRegion<jdouble, jdoubleArray>;
        table.SetShortArrayRegion = setRegion<jshort, jshortArray>;
        table.SetLongArrayRegion = setRegion<jlong, jlongArray>;
    }
};

template<class T> static void writeAll(const std::vector<T>& values) {
    if (std::fwrite(values.data(), sizeof(T), values.size(), stdout) != values.size()) fail("output write failed");
}

static uint32_t randomWord(uint32_t& seed) {
    seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return seed;
}

static void rawFixture(JNIEnv* env, int width, int height, int cfa, int workers, int band,
                       const char* optionalSource = nullptr, double scale = 0.25, double nr = 0.8125, double nb = 0.5625) {
    std::vector<jshort> raw(size_t(width) * height);
    uint32_t seed = 0xe949cf75u;
    for (size_t i = 0; i < raw.size(); ++i) {
        const uint32_t noise = randomWord(seed);
        const size_t x = i % width, y = i / width;
        raw[i] = static_cast<jshort>(y % 43 < 11 ? (x % 4 < 2 ? 0 : 65535) : noise);
    }
    if (optionalSource) {
        auto* f = std::fopen(optionalSource, "rb");
        if (!f || std::fread(raw.data(), sizeof(jshort), raw.size(), f) != raw.size() || std::fgetc(f) != EOF)
            fail("invalid raw input");
        std::fclose(f);
    }
    ArrayView a(raw);
    const int gridWidth = std::min(103, width - 32), gridHeight = std::min(79, height - 32);
    for (const bool sampled : {false, true}) {
        jlong session = AMAZE(nativeOpen)(env, nullptr, a.as<jshortArray>(), width, height, cfa, scale, nr, nb, workers);
        if (!session) fail("nativeOpen returned zero");
        std::vector<jshort> samples(gridWidth * gridHeight * 3, 0x1327);
        ArrayView s(samples);
        for (int top = 0; top < height; top += band) {
            const int rows = std::min(band, height-top);
            if (sampled) {
                AMAZE(nativeReadSampledBand)(env, nullptr, session, top, rows, gridWidth, gridHeight, s.as<jshortArray>());
            } else {
                std::vector<jshort> bandRgb(size_t(width) * rows * 3, 0x65bf);
                ArrayView rgb(bandRgb);
                AMAZE(nativeReadBand)(env, nullptr, session, top, rows, rgb.as<jshortArray>());
                writeAll(bandRgb);
            }
        }
        if (sampled) writeAll(samples);
        AMAZE(nativeClose)(env, nullptr, session);
    }
}

static void colourFixture(JNIEnv* env, int pixels, int word, bool cc1First, bool cache, bool unbounded) {
    std::vector<jshort> rgb(size_t(pixels)*3);
    uint32_t seed=0x238b7323u;
    for (size_t i=0; i<rgb.size(); ++i) {
        const uint32_t noise=randomWord(seed);
        const size_t pixel=i/3;
        rgb[i] = static_cast<jshort>(pixel%29 == 0 ? 0 : pixel%29 == 1 ? 65535 : pixel%29 == 2 ? 8191 : noise);
    }
    std::vector<jint> tone(10240), dg(32768), argb(pixels, 0x76767676), gain={263,257,339};
    for (size_t i=0; i<tone.size(); ++i) tone[i]=24000+static_cast<jint>(i%2049);
    for (size_t i=0; i<dg.size(); ++i) dg[i]=static_cast<jint>((i*7/5)%16384);
    if (unbounded) { dg[0]=-17; dg[16383]=65535; }
    std::vector<jdouble> source={1.2,-.2,.02, .01, .92,.11, -.18,.04,1.32};
    std::vector<jdouble> working={.89,.12,-.01, -.12, 1.05,.09, -.25,.16,1.2};
    std::vector<jdouble> out={1.4,-.3,-.1, -.15,1.4,-.25, -.1,-.2,1.3};
    std::vector<jlong> counts(24), perf(12);
    for (int i=0; i<24; ++i) counts[i]=17*i+1;
    ArrayView a(rgb), b(source), c(gain), d(working), e(out), f(tone), g(dg), h(argb), j(counts), k(perf);
    auto invoke = [&](auto function, auto... extra) {
        return function(env, nullptr, a.as<jshortArray>(), pixels, 1.625, b.as<jdoubleArray>(), c.as<jintArray>(),
                        d.as<jdoubleArray>(), e.as<jdoubleArray>(), f.as<jintArray>(), g.as<jintArray>(),
                        h.as<jintArray>(), j.as<jlongArray>(), cc1First, cache, k.as<jlongArray>(), extra...);
    };
    if (!(word < 0 ? invoke(COLOUR) : invoke(SATURATION, word))) fail("native colour returned false");
    writeAll(argb); writeAll(counts);
    // Concurrent replacements affect hit counts. Every attempted lookup must still be accounted for.
    if (perf[4] + perf[5] != (cache ? pixels : 0)) fail("invalid cache accounting");
    if (perf[6] != std::max(1, std::min(4, pixels/32768)) || perf[7] != 4194304 ||
        perf[8] != pixels || perf[9] != cache || perf[10] != 1) fail("invalid tile telemetry");
    if (perf[6] == 1) writeAll(std::vector<jlong>{perf[4], perf[5]});
}

#ifdef M10R_EMBED_APK
extern "C" void initLinkedModules();
#endif
int main(int argc, char** argv) {
#ifdef M10R_EMBED_APK
    initLinkedModules();
#endif
    TestEnv env;
    if (argc==2 && std::strcmp(argv[1],"colour")==0) {
        // Threshold boundary, short fallback, uneven multithread tile, cache on/off, clipping counters,
        // both matrix orderings and saturation JNI (neutral + two non-neutral words).
        for (int n : {17, 16383, 16384, 131075}) {
            for (int word : {-1, 8192, 6041, 11003}) {
                for (bool cc1 : {true,false}) for (bool cache : {true,false}) for (bool bad : {false,true})
                    colourFixture(&env.jni, n, word, cc1, cache, bad);
            }
        }
    } else if (argc==2 && std::strcmp(argv[1],"raw")==0) {
        rawFixture(&env.jni, 65, 67, 0, 1, 128);
        rawFixture(&env.jni, 257, 263, 1, 3, 128);
        rawFixture(&env.jni, 512, 519, 2, 4, 256);
        rawFixture(&env.jni, 527, 553, 3, 8, 256);
    } else if (argc==8 && std::strcmp(argv[1],"raw-file")==0) {
        rawFixture(&env.jni, std::atoi(argv[2]),std::atoi(argv[3]),std::atoi(argv[4]),std::atoi(argv[5]),
                   std::atoi(argv[6]), argv[7]);
    } else fail("expected raw, colour or raw-file width height cfa workers band path");
    if (std::fflush(stdout)) fail("flush failed");
    return 0;
}
