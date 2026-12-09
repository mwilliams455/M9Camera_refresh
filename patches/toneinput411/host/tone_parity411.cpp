// 4.11 native colour check (TONEINPUT411). Reuses the 3.97 fixtures (patches/m10rrender397/host)
// and changes only what the colour case does with each output:
//   - built with M10R_TONE_CACHE_UNUSED (4.11 and later), the tone cache must stay untouched,
//     because nothing in the photo kernel looks TONECAL1A up any more;
//   - built with M10R_REAPPLY_TONECAL1A, every output pixel is passed through
//     m10r_tonecal1a::apply before it is written. 4.10's output must then match byte for byte,
//     which proves that dropping TONECAL1A is the only change to the native colour kernel.
// The 15000/16383 input level lives in the Java colour matrices, so the fixture's own matrices
// reach both kernels unchanged.
#define main parity397_main
#define colourFixture colourFixture397
#include "../../m10rrender397/host/m10r_native_parity.cpp"
#undef main
#undef colourFixture
#ifdef M10R_REAPPLY_TONECAL1A
#include "m10rToneCal1A.h"
#endif

static void colourFixture411(JNIEnv* env, int pixels, int word, bool cc1First, bool cache, bool unbounded) {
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
#ifdef M10R_REAPPLY_TONECAL1A
    for (jint& p : argb) p = static_cast<jint>(m10r_tonecal1a::apply(static_cast<uint32_t>(p)));
#endif
    writeAll(argb); writeAll(counts);
#ifdef M10R_TONE_CACHE_UNUSED
    if (perf[4] != 0 || perf[5] != 0) fail("the photo kernel still looks TONECAL1A up");
#else
    if (perf[4] + perf[5] != (cache ? pixels : 0)) fail("invalid cache accounting");
#endif
    if (perf[6] != std::max(1, std::min(4, pixels/32768)) || perf[7] != 4194304 ||
        perf[8] != pixels || perf[9] != cache || perf[10] != 1) fail("invalid tile telemetry");
}

int main(int argc, char** argv) {
    TestEnv env;
    if (argc==2 && std::strcmp(argv[1],"colour")==0) {
        // The 3.97 grid: threshold boundary, short fallback, uneven multithread tile, cache on/off,
        // clipping counters, both matrix orderings and saturation JNI (neutral + two non-neutral words).
        for (int n : {17, 16383, 16384, 131075}) {
            for (int word : {-1, 8192, 6041, 11003}) {
                for (bool cc1 : {true,false}) for (bool cache : {true,false}) for (bool bad : {false,true})
                    colourFixture411(&env.jni, n, word, cc1, cache, bad);
            }
        }
    } else if (argc==2 && std::strcmp(argv[1],"raw")==0) {
        rawFixture(&env.jni, 65, 67, 0, 1, 128);
        rawFixture(&env.jni, 257, 263, 1, 3, 128);
        rawFixture(&env.jni, 512, 519, 2, 4, 256);
        rawFixture(&env.jni, 527, 553, 3, 8, 256);
    } else fail("expected raw or colour");
    if (std::fflush(stdout)) fail("flush failed");
    return 0;
}
