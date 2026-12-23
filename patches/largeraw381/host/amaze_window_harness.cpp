// LARGERAW381 host harness: drives the real M10-R AMaZE JNI entry points
// (nativeOpen/ReadBand/ReadSampledBand/Close) through a minimal JNIEnv, exactly
// as M10RNativeRenderer and M10RExposureProbe1B call them, and writes every
// output byte so two source trees can be compared bit for bit.
//
// usage: harness W H CFA SCALE NR NB WORKERS SEED OUT_PREFIX
#include <jni.h>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

extern "C" {
jlong Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeOpen(JNIEnv*,jclass,jshortArray,jint,jint,jint,jdouble,jdouble,jdouble,jint);
void Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeReadBand(JNIEnv*,jclass,jlong,jint,jint,jshortArray);
void Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeReadSampledBand(JNIEnv*,jclass,jlong,jint,jint,jint,jint,jshortArray);
void Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeClose(JNIEnv*,jclass,jlong);
}

namespace {
struct Shorts { std::vector<jshort> v; };
Shorts* as(jobject o) { return reinterpret_cast<Shorts*>(o); }
bool pending = false;
std::string pendingText;
int globalRefs = 0;
// Source rows the native code read (one counter per row), to prove the window.
std::vector<int>* rowReads = nullptr;
const Shorts* source = nullptr;
int sourceWidth = 0;

jsize GetArrayLength(JNIEnv*, jarray a) { return jsize(as(a)->v.size()); }
void GetShortArrayRegion(JNIEnv*, jshortArray a, jsize start, jsize len, jshort* buf) {
    Shorts* s = as(a);
    if (start < 0 || len < 0 || size_t(start) + size_t(len) > s->v.size()) { pending = true; pendingText = "AIOOBE get"; return; }
    std::memcpy(buf, s->v.data() + start, size_t(len) * sizeof(jshort));
    if (s == source && rowReads && len > 0)
        for (jsize y = start / sourceWidth; y <= (start + len - 1) / sourceWidth; ++y) ++(*rowReads)[y];
}
void SetShortArrayRegion(JNIEnv*, jshortArray a, jsize start, jsize len, const jshort* buf) {
    Shorts* s = as(a);
    if (start < 0 || len < 0 || size_t(start) + size_t(len) > s->v.size()) { pending = true; pendingText = "AIOOBE set"; return; }
    std::memcpy(s->v.data() + start, buf, size_t(len) * sizeof(jshort));
}
// SHAREDLOAD487 writes a finished band straight into the Java array.
void* GetPrimitiveArrayCritical(JNIEnv*, jarray a, jboolean* copy) { if (copy) *copy = JNI_FALSE; return as(a)->v.data(); }
void ReleasePrimitiveArrayCritical(JNIEnv*, jarray, void*, jint) {}
jboolean ExceptionCheck(JNIEnv*) { return pending ? JNI_TRUE : JNI_FALSE; }
jclass FindClass(JNIEnv*, const char* name) { pendingText = name; return reinterpret_cast<jclass>(1); }
jint ThrowNew(JNIEnv*, jclass, const char* msg) { pending = true; pendingText += std::string(": ") + msg; return 0; }
void DeleteLocalRef(JNIEnv*, jobject) {}
jobject NewGlobalRef(JNIEnv*, jobject o) { ++globalRefs; return o; }
void DeleteGlobalRef(JNIEnv*, jobject) { --globalRefs; }

// Peak resident memory of this process image (VmHWM resets at exec, unlike ru_maxrss).
long peakKb() {
    std::ifstream status("/proc/self/status");
    for (std::string line; std::getline(status, line);)
        if (line.rfind("VmHWM:", 0) == 0) return std::atol(line.c_str() + 6);
    return -1;
}
[[noreturn]] void fail(const char* where) {
    std::fprintf(stderr, "FAIL %s: %s\n", where, pendingText.c_str());
    std::exit(2);
}
uint64_t state;
uint32_t next() {  // splitmix64
    uint64_t z = (state += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return uint32_t((z ^ (z >> 31)) >> 32);
}
// Integer scene: gradients, hard edges, fine stripes, colour patches, clipped
// highlights and black, plus per-pixel noise. Same bytes on every host.
std::vector<jshort> scene(int w, int h, int cfa, double scale) {
    std::vector<jshort> raw(size_t(w) * h);
    const int peak = int(65535 * scale);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        const int site = ((y & 1) << 1) | (x & 1);
        int64_t v = int64_t(x) * peak / (2 * w) + int64_t(y) * peak / (3 * h);
        if (((x / 37) + (y / 29)) & 1) v += peak / 5;                 // checker edges
        if ((x % 7) < 2 && y > h / 3 && y < h / 2) v = peak / 9;       // fine stripes
        if (x > w / 2 && x < 3 * w / 4 && y > h / 4 && y < h / 3)       // colour patch
            v = (site == (cfa & 3) ? peak * 3 / 4 : peak / 6);
        if (x > w / 8 && x < w / 4 && y > 2 * h / 3 && y < 3 * h / 4) v = 65535; // clipped
        if (x < w / 16 && y > 3 * h / 4) v = 0;                                   // black
        v += int64_t(next() % 1025) - 512;
        raw[size_t(y) * w + x] = jshort(uint16_t(v < 0 ? 0 : v > 65535 ? 65535 : v));
    }
    return raw;
}
}

int main(int argc, char** argv) {
    if (argc != 10) { std::fprintf(stderr, "usage\n"); return 1; }
    const int w = std::atoi(argv[1]), h = std::atoi(argv[2]), cfa = std::atoi(argv[3]);
    const double scale = std::atof(argv[4]), nr = std::atof(argv[5]), nb = std::atof(argv[6]);
    const int workers = std::atoi(argv[7]);
    state = std::strtoull(argv[8], nullptr, 10);
    const std::string out = argv[9];

    JNINativeInterface_ table{};
    table.GetArrayLength = GetArrayLength;
    table.GetShortArrayRegion = GetShortArrayRegion;
    table.SetShortArrayRegion = SetShortArrayRegion;
    table.GetPrimitiveArrayCritical = GetPrimitiveArrayCritical;
    table.ReleasePrimitiveArrayCritical = ReleasePrimitiveArrayCritical;
    table.ExceptionCheck = ExceptionCheck;
    table.FindClass = FindClass;
    table.ThrowNew = ThrowNew;
    table.DeleteLocalRef = DeleteLocalRef;
    table.NewGlobalRef = NewGlobalRef;
    table.DeleteGlobalRef = DeleteGlobalRef;
    JNIEnv env{}; env.functions = &table;

    Shorts raw{scene(w, h, cfa, scale)};
    source = &raw; sourceWidth = w;
    std::vector<int> reads(h, 0);
    rowReads = &reads;
    auto jarr = [](Shorts& s) { return reinterpret_cast<jshortArray>(&s); };

    // Photographic path: M10RNativeRenderer, 256-row bands, EA border prefilled.
    const auto start = std::chrono::steady_clock::now();
    jlong handle = Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeOpen(&env, nullptr, jarr(raw), w, h, cfa, scale, nr, nb, workers);
    if (pending || !handle) fail("open");
    const auto opened = std::chrono::steady_clock::now();
    std::ofstream bands(out + ".bands", std::ios::binary);
    Shorts rgb{std::vector<jshort>(size_t(w) * 256 * 3)};
    for (int top = 0; top < h; top += 256) {
        const int rows = std::min(256, h - top);
        for (size_t i = 0; i < size_t(w) * rows * 3; ++i) rgb.v[i] = jshort(uint16_t(i * 2654435761u >> 16));
        Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeReadBand(&env, nullptr, handle, top, rows, jarr(rgb));
        if (pending) fail("readBand");
        bands.write(reinterpret_cast<const char*>(rgb.v.data()), std::streamsize(size_t(w) * rows * 3 * sizeof(jshort)));
    }
    const auto banded = std::chrono::steady_clock::now();
    const long bandPeakKb = peakKb();
    Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeClose(&env, nullptr, handle);
    rowReads = nullptr;
    int maxReads = 0;
    for (int r : reads) maxReads = std::max(maxReads, r);

    // Meter path: M10RExposureProbe1B, sampled grid per 256-row band.
    const int gw = std::min(64, w - 32), gh = std::min(48, h - 32);
    Shorts samples{std::vector<jshort>(size_t(gw) * gh * 3, jshort(0x5a5a))};
    handle = Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeOpen(&env, nullptr, jarr(raw), w, h, cfa, scale, nr, nb, workers);
    if (pending || !handle) fail("open sampled");
    for (int top = 0; top < h; top += 256) {
        Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeReadSampledBand(&env, nullptr, handle, top, std::min(256, h - top), gw, gh, jarr(samples));
        if (pending) fail("readSampledBand");
    }
    Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeClose(&env, nullptr, handle);
    std::ofstream(out + ".samples", std::ios::binary).write(reinterpret_cast<const char*>(samples.v.data()), std::streamsize(samples.v.size() * sizeof(jshort)));

    // A band out of order must still be refused, then the session closes cleanly.
    handle = Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeOpen(&env, nullptr, jarr(raw), w, h, cfa, scale, nr, nb, workers);
    if (pending || !handle) fail("open order");
    bool refused = true;
    if (h > 256) {
        Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeReadBand(&env, nullptr, handle, 256, std::min(256, h - 256), jarr(rgb));
        refused = pending; pending = false;
    }
    Java_com_particlesdevs_photoncamera_m10r_M10RAmaze1A_nativeClose(&env, nullptr, handle);

    using ms = std::chrono::duration<double, std::milli>;
    std::printf("{\"openMs\":%.3f,\"bandsMs\":%.3f,\"peakKb\":%ld,\"maxSourceRowReads\":%d,"
                "\"outOfOrderRefused\":%s,\"leakedGlobalRefs\":%d}\n",
                ms(opened - start).count(), ms(banded - opened).count(), bandPeakKb, maxReads,
                refused ? "true" : "false", globalRefs);
    return 0;
}
